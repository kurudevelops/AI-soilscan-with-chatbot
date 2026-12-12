class ChatMessage {
  final String text;
  final bool fromUser;
  final List<String> suggestions;

  const ChatMessage({
    required this.text,
    required this.fromUser,
    this.suggestions = const [],
  });
}
