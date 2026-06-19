import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/app_state.dart';
import '../widgets/action_log_list.dart';
import '../widgets/status_card.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AppState>().connectWebSocket();
    });
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final cs = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Screen Icon Bot'),
        actions: [
          Icon(
            app.connected ? Icons.wifi : Icons.wifi_off,
            color: app.connected ? cs.primary : cs.error,
          ),
          const SizedBox(width: 16),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          app.connectWebSocket();
          await app.sendCommand('start');
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            StatusCard(status: app.status, connected: app.connected),
            const SizedBox(height: 12),
            if (app.status.thumbnail != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: Image.memory(
                  app.status.thumbnail!,
                  height: 180,
                  width: double.infinity,
                  fit: BoxFit.cover,
                ),
              ),
            const SizedBox(height: 16),
            Text('Remote Controls', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  onPressed: () => app.sendCommand('start'),
                  icon: const Icon(Icons.play_arrow),
                  label: const Text('Start'),
                ),
                FilledButton.tonalIcon(
                  onPressed: () => app.sendCommand('pause'),
                  icon: const Icon(Icons.pause),
                  label: const Text('Pause'),
                ),
                FilledButton.tonalIcon(
                  onPressed: () => app.sendCommand('stop'),
                  icon: const Icon(Icons.stop),
                  label: const Text('Stop'),
                ),
                OutlinedButton.icon(
                  onPressed: () => app.sendCommand('click', x: 320, y: 180),
                  icon: const Icon(Icons.touch_app),
                  label: const Text('Test Click'),
                ),
              ],
            ),
            const SizedBox(height: 24),
            Text('Action Log', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            ActionLogList(entries: app.actionLog),
          ],
        ),
      ),
    );
  }
}
