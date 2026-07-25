import 'package:drift/drift.dart';

@DataClassName('ClothingRow')
class Clothing extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get brand => text().withDefault(const Constant(''))();
  TextColumn get category => text().withDefault(const Constant('上衣'))();
  TextColumn get season => text().withDefault(const Constant('春季'))();
  TextColumn get image => text().withDefault(const Constant(''))();
  TextColumn get createdAt => text().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

@DataClassName('AiConfigRow')
class AiConfig extends Table {
  TextColumn get key => text()();
  TextColumn get value => text().withDefault(const Constant(''))();

  @override
  Set<Column> get primaryKey => {key};
}

@DataClassName('UserRow')
class Users extends Table {
  TextColumn get username => text()();
  TextColumn get password => text()();
  TextColumn get role => text().withDefault(const Constant('user'))();
  TextColumn get createdAt => text().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {username};
}

@DataClassName('SettingRow')
class Settings extends Table {
  TextColumn get key => text()();
  TextColumn get value => text().withDefault(const Constant(''))();

  @override
  Set<Column> get primaryKey => {key};
}

@DataClassName('EmbeddingRow')
class Embeddings extends Table {
  TextColumn get docId => text()();
  TextColumn get content => text()();
  TextColumn get embeddingJson => text()();
  TextColumn get metadataJson => text().withDefault(const Constant('{}'))();

  @override
  Set<Column> get primaryKey => {docId};
}
