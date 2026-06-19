import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'api_service.dart';

class MonitorStatus {
  final double fps;
  final String state;
  final double confidence;
  final Uint8List? thumbnail;
  final Map<String, dynamic>? lastAction;
  final DateTime updatedAt;

  MonitorStatus({
    required this.fps,
    required this.state,
    required this.confidence,
    this.thumbnail,
    this.lastAction,
    required this.updatedAt,
  });

  factory MonitorStatus.empty() => MonitorStatus(
        fps: 0,
        state: 'DISCONNECTED',
        confidence: 0,
        updatedAt: DateTime.now(),
      );
}

class AppState extends ChangeNotifier {
  String serverUrl = 'http://192.168.0.10:8000';
  String apiToken = 'dev-secret-token-change-me';
  double confidenceThreshold = 0.75;

  MonitorStatus status = MonitorStatus.empty();
  final List<String> actionLog = [];
  bool connected = false;

  WebSocketChannel? _channel;
  StreamSubscription? _sub;
  Timer? _reconnectTimer;
  int _reconnectAttempt = 0;

  late ApiService _api;

  AppState() {
    _api = ApiService(serverUrl: serverUrl, token: apiToken);
    _loadPrefs();
  }

  Future<void> _loadPrefs() async {
    final prefs = await SharedPreferences.getInstance();
    serverUrl = prefs.getString('serverUrl') ?? serverUrl;
    apiToken = prefs.getString('apiToken') ?? apiToken;
    confidenceThreshold = prefs.getDouble('confidenceThreshold') ?? confidenceThreshold;
    _api = ApiService(serverUrl: serverUrl, token: apiToken);
    notifyListeners();
  }

  Future<void> savePrefs() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('serverUrl', serverUrl);
    await prefs.setString('apiToken', apiToken);
    await prefs.setDouble('confidenceThreshold', confidenceThreshold);
    _api = ApiService(serverUrl: serverUrl, token: apiToken);
    notifyListeners();
  }

  String get wsUrl {
    final base = serverUrl.replaceFirst('https://', 'wss://').replaceFirst('http://', 'ws://');
    return '$base/ws/monitor?token=$apiToken';
  }

  void connectWebSocket() {
    disconnectWebSocket();
    try {
      _channel = WebSocketChannel.connect(Uri.parse(wsUrl));
      connected = true;
      _reconnectAttempt = 0;
      _log('WebSocket connected');
      _sub = _channel!.stream.listen(_onMessage, onError: _onError, onDone: _onDone);
      notifyListeners();
    } catch (e) {
      _log('WebSocket error: $e');
      _scheduleReconnect();
    }
  }

  void _onMessage(dynamic data) {
    try {
      final json = jsonDecode(data as String) as Map<String, dynamic>;
      if (json['type'] != 'status') return;

      Uint8List? thumb;
      final b64 = json['thumbnail_b64'] as String?;
      if (b64 != null && b64.isNotEmpty) {
        thumb = base64Decode(b64);
      }

      status = MonitorStatus(
        fps: (json['fps'] as num?)?.toDouble() ?? 0,
        state: json['state'] as String? ?? 'UNKNOWN',
        confidence: (json['model_confidence'] as num?)?.toDouble() ?? 0,
        thumbnail: thumb,
        lastAction: json['last_action'] as Map<String, dynamic>?,
        updatedAt: DateTime.now(),
      );

      final action = json['last_action'];
      if (action != null) {
        _log('Action: ${action['action']} @ (${action['x']}, ${action['y']})');
      }
      notifyListeners();
    } catch (e) {
      _log('Parse error: $e');
    }
  }

  void _onError(Object error) {
    _log('WS error: $error');
    connected = false;
    notifyListeners();
    _scheduleReconnect();
  }

  void _onDone() {
    _log('WS closed');
    connected = false;
    notifyListeners();
    _scheduleReconnect();
  }

  void _scheduleReconnect() {
    _reconnectTimer?.cancel();
    _reconnectAttempt++;
    final delay = Duration(seconds: (2 * _reconnectAttempt).clamp(2, 30));
    _reconnectTimer = Timer(delay, connectWebSocket);
  }

  void disconnectWebSocket() {
    _reconnectTimer?.cancel();
    _sub?.cancel();
    _channel?.sink.close();
    _channel = null;
    connected = false;
    notifyListeners();
  }

  Future<void> sendCommand(String action, {int? x, int? y}) async {
    await _api.sendCommand(action: action, x: x, y: y);
    _log('Sent command: $action');
    notifyListeners();
  }

  void _log(String msg) {
    final line = '[${DateTime.now().toIso8601String()}] $msg';
    actionLog.insert(0, line);
    if (actionLog.length > 100) actionLog.removeLast();
  }

  @override
  void dispose() {
    disconnectWebSocket();
    super.dispose();
  }
}
