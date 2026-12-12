import 'dart:convert';
import 'package:http/http.dart' as http;

import '../../../core/config/app_config.dart';
import '../../soil_scanner/domain/scan_record.dart';
import '../domain/chat_message.dart';

class ChatRepository {
  /// Sends a question to POST /api/v1/chat. [lang] is 'auto', 'en' or 'il'.
  /// When [scan] is a synced result, its N/P/K levels are sent so AgriBot can
  /// answer about that specific scan, and its soil colour so it can describe the soil.
  Future<ChatMessage> ask(String message, {String lang = 'auto', ScanRecord? scan}) async {
    final body = {
      'message': message,
      'lang': lang,
      if (scan != null && scan.nitrogen != null)
        'scan': {
          'N': scan.nitrogen,
          'P': scan.phosphorus,
          'K': scan.potassium,
          ...?scan.soilProfile,
          if (scan.qcFlags != null && scan.qcFlags!.isNotEmpty) 'qc': scan.qcFlags,
        },
    };

    final response = await http
        .post(
          Uri.parse('${AppConfig.apiBaseUrl}/api/v1/chat'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(const Duration(seconds: 20));

    if (response.statusCode != 200) {
      throw Exception('Server returned ${response.statusCode}: ${response.body}');
    }

    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ChatMessage(
      text: data['reply'] as String,
      fromUser: false,
      suggestions: (data['suggestions'] as List<dynamic>).cast<String>(),
    );
  }
}
