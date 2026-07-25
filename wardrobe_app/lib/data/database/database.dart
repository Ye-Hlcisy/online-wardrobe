import 'dart:convert';
import 'package:crypto/crypto.dart';
import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import '../../config/constants.dart';
import '../../models/clothing_item.dart';
import '../../models/user.dart';
import '../../config/app_config.dart';

class AppDatabase {
  static AppDatabase? _instance;
  late Database _db;

  static AppDatabase get instance => _instance!;

  static Future<AppDatabase> init() async {
    if (_instance != null) return _instance!;
    _instance = AppDatabase();
    final dir = await getApplicationDocumentsDirectory();
    final dbPath = p.join(dir.path, 'wardrobe.db');
    _instance!._db = await openDatabase(
      dbPath,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE clothing (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            brand TEXT DEFAULT '',
            category TEXT DEFAULT '上衣',
            season TEXT DEFAULT '春季',
            image TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now','localtime'))
          )
        ''');
        await db.execute('''
          CREATE TABLE ai_config (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
          )
        ''');
        await db.execute('''
          CREATE TABLE users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT DEFAULT (datetime('now','localtime'))
          )
        ''');
        await db.execute('''
          CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
          )
        ''');
        // 嵌入缓存表（用于 RAG）
        await db.execute('''
          CREATE TABLE embedding_cache (
            doc_id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            embedding_json TEXT NOT NULL,
            metadata_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT (datetime('now','localtime'))
          )
        ''');
        // 默认账户
        final adminHash =
            sha256.convert(utf8.encode('admin123')).toString();
        final userHash =
            sha256.convert(utf8.encode('123456')).toString();
        await db.insert('users', {
          'username': 'admin',
          'password': adminHash,
          'role': 'admin',
        });
        await db.insert('users', {
          'username': 'user',
          'password': userHash,
          'role': 'user',
        });
      },
    );
    return _instance!;
  }

  // ==================== Clothing CRUD ====================

  Future<List<ClothingItem>> getClothing({
    String? category,
    String? season,
  }) async {
    var sql = 'SELECT * FROM clothing WHERE 1=1';
    final params = <dynamic>[];
    if (category != null && category != '全部') {
      sql += ' AND category = ?';
      params.add(category);
    }
    if (season != null && season != '全部') {
      sql += ' AND season = ?';
      params.add(season);
    }
    sql += ' ORDER BY created_at DESC';
    final rows = await _db.rawQuery(sql, params);
    return rows.map(_rowToClothing).toList();
  }

  Future<List<ClothingItem>> getAllClothing() async {
    final rows = await _db.query('clothing', orderBy: 'created_at DESC');
    return rows.map(_rowToClothing).toList();
  }

  Future<void> insertClothing(ClothingItem item) async {
    await _db.insert('clothing', {
      'id': item.id,
      'name': item.name,
      'brand': item.brand,
      'category': item.category,
      'season': item.season,
      'image': item.image,
    });
  }

  Future<void> updateClothing(ClothingItem item) async {
    await _db.update(
      'clothing',
      {
        'name': item.name,
        'brand': item.brand,
        'category': item.category,
        'season': item.season,
      },
      where: 'id = ?',
      whereArgs: [item.id],
    );
  }

  Future<void> deleteClothing(String id) async {
    await _db.delete('clothing', where: 'id = ?', whereArgs: [id]);
  }

  ClothingItem _rowToClothing(Map<String, dynamic> row) => ClothingItem(
        id: row['id'] as String,
        name: row['name'] as String,
        brand: (row['brand'] as String?) ?? '',
        category: (row['category'] as String?) ?? '上衣',
        season: (row['season'] as String?) ?? '春季',
        image: (row['image'] as String?) ?? '',
        createdAt: DateTime.tryParse((row['created_at'] as String?) ?? '') ??
            DateTime.now(),
      );

  // ==================== Auth ====================

  Future<User?> authenticate(String username, String password) async {
    final hash = sha256.convert(utf8.encode(password)).toString();
    final rows = await _db.query(
      'users',
      where: 'username = ? AND password = ?',
      whereArgs: [username, hash],
    );
    if (rows.isEmpty) return null;
    return User.fromJson(rows.first);
  }

  Future<String?> register(String username, String password) async {
    if (username.isEmpty || password.length < 4) {
      return '密码至少4位';
    }
    final existing = await _db.query(
      'users',
      where: 'username = ?',
      whereArgs: [username],
    );
    if (existing.isNotEmpty) return '用户名已存在';
    final hash = sha256.convert(utf8.encode(password)).toString();
    await _db.insert('users', {
      'username': username,
      'password': hash,
      'role': 'user',
    });
    return null; // success
  }

  Future<List<User>> getUsers() async {
    final rows = await _db.query('users', orderBy: 'created_at');
    return rows.map(User.fromJson).toList();
  }

  // ==================== Settings ====================

  Future<String?> getSetting(String key) async {
    final rows = await _db.query(
      'settings',
      where: 'key = ?',
      whereArgs: [key],
    );
    if (rows.isEmpty) return null;
    return rows.first['value'] as String?;
  }

  Future<void> setSetting(String key, String value) async {
    await _db.insert(
      'settings',
      {'key': key, 'value': value},
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  // ==================== AI Config ====================

  Future<AppConfig> getAiConfig() async {
    final rows = await _db.query('ai_config');
    final map = <String, String>{};
    for (final row in rows) {
      map[row['key'] as String] = (row['value'] as String?) ?? '';
    }
    return AppConfig.fromJson(map);
  }

  Future<void> saveAiConfig(AppConfig config) async {
    for (final entry in config.toJson().entries) {
      await _db.insert(
        'ai_config',
        {'key': entry.key, 'value': entry.value},
        conflictAlgorithm: ConflictAlgorithm.replace,
      );
    }
  }

  // ==================== Embedding Cache ====================

  Future<void> saveEmbedding(
    String docId,
    String content,
    List<double> embedding, {
    Map<String, dynamic>? metadata,
  }) async {
    await _db.insert(
      'embedding_cache',
      {
        'doc_id': docId,
        'content': content,
        'embedding_json': jsonEncode(embedding),
        'metadata_json': jsonEncode(metadata ?? {}),
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<Map<String, List<double>>> getAllEmbeddings() async {
    final rows = await _db.query('embedding_cache');
    final result = <String, List<double>>{};
    for (final row in rows) {
      final list = (jsonDecode(row['embedding_json'] as String) as List)
          .map((e) => (e as num).toDouble())
          .toList();
      result[row['doc_id'] as String] = list;
    }
    return result;
  }

  Future<List<Map<String, dynamic>>> getEmbeddingRows() async {
    return _db.query('embedding_cache');
  }

  Future<void> clearEmbeddings() async {
    await _db.delete('embedding_cache');
  }

  // ==================== Export / Import ====================

  Future<String> exportToJson() async {
    final items = await getAllClothing();
    return jsonEncode(items.map((i) => i.toJson()).toList());
  }

  Future<int> importFromJson(String jsonStr) async {
    final list = jsonDecode(jsonStr) as List;
    var count = 0;
    for (final item in list) {
      try {
        final clothing = ClothingItem.fromJson(item as Map<String, dynamic>);
        await _db.insert(
          'clothing',
          {
            'id': clothing.id,
            'name': clothing.name,
            'brand': clothing.brand,
            'category': clothing.category,
            'season': clothing.season,
            'image': clothing.image,
          },
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
        count++;
      } catch (_) {}
    }
    return count;
  }
}
