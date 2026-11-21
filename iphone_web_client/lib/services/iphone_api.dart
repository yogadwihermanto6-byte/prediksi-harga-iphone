import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import '../models/prediction_result.dart';
import '../models/vision_result.dart';

class IphoneApi {
  static const baseUrl = 'http://127.0.0.1:8000';

  static Future<PredictionResult> predict({
    required String model,
    required String seri,
    required String storage,
    required int batteryHealth,
    required String kondisiFisik,
    required String kelengkapan,
    required String statusGaransi,
    required int sisaGaransi,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/v1/predict'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'model': model,
        'seri': seri,
        'storage': storage,
        'battery_health': batteryHealth,
        'kondisi_fisik': kondisiFisik,
        'kelengkapan': kelengkapan,
        'status_garansi': statusGaransi,
        'sisa_garansi': sisaGaransi,
      }),
    ).timeout(const Duration(seconds: 10));

    if (response.statusCode != 200) {
      throw Exception('Server gagal (${response.statusCode})');
    }

    return PredictionResult.fromJson(jsonDecode(response.body));
  }

  static Future<VisionResult> detectConditionSixSides({
    required List<Uint8List> imageBytesList,
    required List<String> filenames,
  }) async {
    if (imageBytesList.length != 6) {
      throw Exception('Wajib melengkapi tepat 6 foto (Depan, Belakang, Atas, Bawah, Kanan, Kiri).');
    }

    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/v1/detect-condition'),
    );

    for (int i = 0; i < imageBytesList.length; i++) {
      request.files.add(
        http.MultipartFile.fromBytes(
          'files',
          imageBytesList[i],
          filename: i < filenames.length ? filenames[i] : 'sisi_${i + 1}.jpg',
        ),
      );
    }

    final streamedResponse = await request.send().timeout(const Duration(seconds: 40));
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      throw Exception(_extractError(response));
    }

    return VisionResult.fromJson(jsonDecode(response.body));
  }

  static Future<BatteryHealthVisionResult> detectBatteryHealth({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/v1/detect-battery-health'),
    );

    request.files.add(
      http.MultipartFile.fromBytes('file', imageBytes, filename: filename),
    );

    final streamedResponse = await request.send().timeout(const Duration(seconds: 30));
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      throw Exception(_extractError(response));
    }

    return BatteryHealthVisionResult.fromJson(jsonDecode(response.body));
  }

  static Future<DeviceInfoVisionResult> detectDeviceInfo({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/v1/detect-device-info'),
    );

    request.files.add(
      http.MultipartFile.fromBytes('file', imageBytes, filename: filename),
    );

    final streamedResponse = await request.send().timeout(const Duration(seconds: 30));
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      throw Exception(_extractError(response));
    }

    return DeviceInfoVisionResult.fromJson(jsonDecode(response.body));
  }

  static String _extractError(http.Response response) {
    String detail = 'Status ${response.statusCode}';
    try {
      final decoded = jsonDecode(response.body);
      if (decoded['detail'] != null) {
        detail = decoded['detail'].toString();
      }
    } catch (_) {}
    return detail;
  }

  static Future<List<dynamic>> getHistory() async {
    final response = await http.get(
      Uri.parse('$baseUrl/api/v1/history'),
    ).timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      return jsonDecode(response.body)['data'] as List<dynamic>;
    }
    return [];
  }

  static Future<List<dynamic>> getDataset({String? model}) async {
    final uri = model != null
        ? Uri.parse('$baseUrl/api/v1/dataset?model=${Uri.encodeComponent(model)}')
        : Uri.parse('$baseUrl/api/v1/dataset');
    final response = await http.get(uri).timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      return jsonDecode(response.body)['data'] as List<dynamic>;
    }
    return [];
  }
}