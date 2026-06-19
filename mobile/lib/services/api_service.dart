import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiService {
  ApiService({required this.serverUrl, required this.token});

  final String serverUrl;
  final String token;

  Map<String, String> get _headers => {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      };

  Future<Map<String, dynamic>> getStatus() async {
    final uri = Uri.parse('$serverUrl/api/v1/status');
    final res = await http.get(uri, headers: _headers);
    if (res.statusCode != 200) {
      throw Exception('Status ${res.statusCode}: ${res.body}');
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> sendCommand({
    required String action,
    int? x,
    int? y,
    Map<String, dynamic>? meta,
  }) async {
    final uri = Uri.parse('$serverUrl/api/v1/command');
    final body = <String, dynamic>{
      'action': action,
      if (x != null) 'x': x,
      if (y != null) 'y': y,
      'meta': meta ?? {'source': 'mobile'},
    };
    final res = await http.post(uri, headers: _headers, body: jsonEncode(body));
    if (res.statusCode != 200) {
      throw Exception('Command failed ${res.statusCode}: ${res.body}');
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }
}
