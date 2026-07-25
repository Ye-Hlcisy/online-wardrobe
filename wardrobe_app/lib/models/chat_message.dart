enum ChatRole { user, assistant, system }

class ChatMessage {
  final String content;
  final ChatRole role;
  final DateTime timestamp;

  const ChatMessage({
    required this.content,
    required this.role,
    required this.timestamp,
  });

  Map<String, dynamic> toApiMessage() => switch (role) {
        ChatRole.user => {'role': 'user', 'content': content},
        ChatRole.assistant => {'role': 'assistant', 'content': content},
        ChatRole.system => {'role': 'system', 'content': content},
      };
}
