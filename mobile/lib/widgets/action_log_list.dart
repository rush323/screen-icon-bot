import 'package:flutter/material.dart';

class ActionLogList extends StatelessWidget {
  const ActionLogList({super.key, required this.entries});

  final List<String> entries;

  @override
  Widget build(BuildContext context) {
    if (entries.isEmpty) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Center(child: Text('No actions yet')),
        ),
      );
    }

    return Card(
      child: ListView.separated(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        itemCount: entries.length.clamp(0, 20),
        separatorBuilder: (_, __) => const Divider(height: 1),
        itemBuilder: (context, i) => ListTile(
          dense: true,
          leading: const Icon(Icons.history, size: 18),
          title: Text(entries[i], style: Theme.of(context).textTheme.bodySmall),
        ),
      ),
    );
  }
}
