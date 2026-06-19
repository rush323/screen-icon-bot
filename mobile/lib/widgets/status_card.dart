import 'package:flutter/material.dart';

import '../services/app_state.dart';

class StatusCard extends StatelessWidget {
  const StatusCard({super.key, required this.status, required this.connected});

  final MonitorStatus status;
  final bool connected;

  Color _stateColor(BuildContext context) {
    switch (status.state) {
      case 'RUNNING':
        return Colors.green;
      case 'PAUSED':
      case 'RECOVERING':
        return Colors.orange;
      case 'EMERGENCY_STOP':
        return Colors.red;
      default:
        return Theme.of(context).colorScheme.outline;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.circle, size: 12, color: _stateColor(context)),
                const SizedBox(width: 8),
                Text(status.state, style: Theme.of(context).textTheme.titleLarge),
                const Spacer(),
                Chip(label: Text(connected ? 'Online' : 'Offline')),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                _Metric(label: 'FPS', value: status.fps.toStringAsFixed(1)),
                _Metric(label: 'Confidence', value: status.confidence.toStringAsFixed(2)),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  const _Metric({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.labelMedium),
          Text(value, style: Theme.of(context).textTheme.headlineSmall),
        ],
      ),
    );
  }
}
