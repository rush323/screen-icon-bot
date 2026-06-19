import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/app_state.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late TextEditingController _urlCtrl;
  late TextEditingController _tokenCtrl;

  @override
  void initState() {
    super.initState();
    final app = context.read<AppState>();
    _urlCtrl = TextEditingController(text: app.serverUrl);
    _tokenCtrl = TextEditingController(text: app.apiToken);
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    _tokenCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();

    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            controller: _urlCtrl,
            decoration: const InputDecoration(
              labelText: 'Server URL',
              hintText: 'http://192.168.0.10:8000',
              border: OutlineInputBorder(),
            ),
            onChanged: (v) => app.serverUrl = v,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _tokenCtrl,
            decoration: const InputDecoration(
              labelText: 'API Token',
              border: OutlineInputBorder(),
            ),
            obscureText: true,
            onChanged: (v) => app.apiToken = v,
          ),
          const SizedBox(height: 24),
          Text('Confidence Threshold: ${app.confidenceThreshold.toStringAsFixed(2)}'),
          Slider(
            value: app.confidenceThreshold,
            min: 0.5,
            max: 0.99,
            divisions: 49,
            label: app.confidenceThreshold.toStringAsFixed(2),
            onChanged: (v) {
              app.confidenceThreshold = v;
              app.notifyListeners();
            },
          ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: () async {
              await app.savePrefs();
              app.connectWebSocket();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Settings saved')),
                );
              }
            },
            child: const Text('Save & Reconnect'),
          ),
        ],
      ),
    );
  }
}
