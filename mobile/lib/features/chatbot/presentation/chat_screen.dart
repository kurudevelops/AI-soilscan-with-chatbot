import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/config/app_config.dart';
import '../../soil_scanner/data/scan_repository.dart';
import '../../soil_scanner/domain/scan_record.dart';
import '../data/chat_repository.dart';
import '../domain/chat_message.dart';

class ChatScreen extends StatefulWidget {
  /// Optional scan the user is asking about (opened from a result card).
  final ScanRecord? scan;
  const ChatScreen({super.key, this.scan});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final ChatRepository _repo = ChatRepository();
  final ScanRepository _scanRepo = ScanRepository();
  late ScanRecord? _scan = widget.scan; // replaced when a photo is scanned from the chat
  final TextEditingController _input = TextEditingController();
  final ScrollController _scroll = ScrollController();
  final List<ChatMessage> _messages = [
    const ChatMessage(
      text: 'Hello! I am AgriBot-CAR. Ask me about your soil scan, NPK, fertilizer, '
          'or "what is <word>". Tap the camera to let me check a soil photo. '
          'You can write in English or Ilokano.',
      fromUser: false,
    ),
  ];
  String _lang = 'auto';
  bool _sending = false;

  static const _quickQuestions = [
    'Describe my soil',
    'Explain my scan result',
    'What fertilizer should I use?',
    'How accurate is the AI?',
    'How should I take the photo?',
  ];

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _send(String text) async {
    text = text.trim();
    if (text.isEmpty || _sending) return;
    _input.clear();
    setState(() {
      _messages.add(ChatMessage(text: text, fromUser: true));
      _sending = true;
    });
    _scrollToEnd();

    ChatMessage reply;
    try {
      reply = await _repo.ask(text, lang: _lang, scan: _scan);
    } catch (_) {
      reply = ChatMessage(
        text: 'AgriBot needs a connection to the server (${AppConfig.apiBaseUrl}). '
            'Your scans still work offline.',
        fromUser: false,
      );
    }
    if (!mounted) return;
    setState(() {
      _messages.add(reply);
      _sending = false;
    });
    _scrollToEnd();
  }

  /// Take or pick a soil photo, analyse it with the scan API, then ask AgriBot to describe it.
  Future<void> _scanFromChat() async {
    if (_sending) return;
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      builder: (sheet) => SafeArea(
        child: Wrap(
          children: [
            ListTile(
              leading: const Icon(Icons.camera_alt_outlined),
              title: const Text('Take a photo'),
              onTap: () => Navigator.pop(sheet, ImageSource.camera),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Choose from gallery'),
              onTap: () => Navigator.pop(sheet, ImageSource.gallery),
            ),
          ],
        ),
      ),
    );
    if (source == null) return;
    final picked = await ImagePicker().pickImage(source: source);
    if (picked == null || !mounted) return;

    setState(() {
      _messages.add(const ChatMessage(text: 'Soil photo sent', fromUser: true));
      _sending = true;
    });
    _scrollToEnd();
    final record = await _scanRepo.queueAndAttemptSync(await picked.readAsBytes());
    if (!mounted) return;
    setState(() => _sending = false);

    if (record.status == 'synced') {
      setState(() => _scan = record);
      await _send('Describe my soil');
    } else {
      setState(() => _messages.add(const ChatMessage(
            text: "I couldn't analyse this photo right now. Check your connection and make sure "
                'the soil is on white paper. The photo is saved in your scan list; tap '
                '"Analyze Now" there later.',
            fromUser: false,
          )));
      _scrollToEnd();
    }
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(
          _scroll.position.maxScrollExtent,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final scan = _scan;
    return Scaffold(
      appBar: AppBar(
        title: const Text('AgriBot-CAR', style: TextStyle(fontWeight: FontWeight.w800)),
        actions: [
          PopupMenuButton<String>(
            tooltip: 'Reply language',
            icon: const Icon(Icons.translate),
            initialValue: _lang,
            onSelected: (v) => setState(() => _lang = v),
            itemBuilder: (_) => const [
              PopupMenuItem(value: 'auto', child: Text('Auto (match my message)')),
              PopupMenuItem(value: 'en', child: Text('English')),
              PopupMenuItem(value: 'il', child: Text('Ilokano')),
            ],
          ),
        ],
      ),
      body: Column(
        children: [
          if (scan != null && scan.nitrogen != null)
            Container(
              width: double.infinity,
              color: const Color(0xFF7CB342).withOpacity(0.12),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              child: Text(
                'Asking about scan: N ${scan.nitrogen} · P ${scan.phosphorus} · K ${scan.potassium}',
                style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Color(0xFF33691E)),
              ),
            ),
          Expanded(
            child: ListView.builder(
              controller: _scroll,
              padding: const EdgeInsets.all(12),
              itemCount: _messages.length,
              itemBuilder: (_, i) => _bubble(_messages[i]),
            ),
          ),
          if (_sending) const LinearProgressIndicator(minHeight: 2),
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                for (final q in _quickQuestions)
                  Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: ActionChip(label: Text(q), onPressed: () => _send(q)),
                  ),
              ],
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 4, 8, 8),
              child: Row(
                children: [
                  IconButton(
                    icon: const Icon(Icons.add_a_photo_outlined),
                    tooltip: 'Check a soil photo',
                    color: const Color(0xFF33691E),
                    onPressed: _sending ? null : _scanFromChat,
                  ),
                  Expanded(
                    child: TextField(
                      controller: _input,
                      textInputAction: TextInputAction.send,
                      onSubmitted: _send,
                      decoration: InputDecoration(
                        hintText: 'Ask about your soil... / Agdamagka...',
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(24)),
                        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.send),
                    color: const Color(0xFF7CB342),
                    onPressed: _sending ? null : () => _send(_input.text),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _bubble(ChatMessage m) {
    return Column(
      crossAxisAlignment: m.fromUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
      children: [
        Container(
          margin: const EdgeInsets.symmetric(vertical: 4),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.8),
          decoration: BoxDecoration(
            color: m.fromUser ? const Color(0xFF7CB342) : Colors.white,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Text(
            m.text.replaceAll('**', ''), // server replies use **bold** markdown
            style: TextStyle(
              color: m.fromUser ? Colors.white : const Color(0xFF232323),
              fontSize: 14,
            ),
          ),
        ),
        if (m.suggestions.isNotEmpty)
          Wrap(
            spacing: 6,
            children: [
              for (final s in m.suggestions) ActionChip(label: Text(s), onPressed: () => _send(s)),
            ],
          ),
      ],
    );
  }
}
