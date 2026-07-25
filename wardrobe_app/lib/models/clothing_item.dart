class ClothingItem {
  final String id;
  final String name;
  final String brand;
  final String category;
  final String season;
  final String image;
  final DateTime createdAt;

  const ClothingItem({
    required this.id,
    required this.name,
    this.brand = '',
    this.category = '上衣',
    this.season = '春季',
    this.image = '',
    required this.createdAt,
  });

  ClothingItem copyWith({
    String? id,
    String? name,
    String? brand,
    String? category,
    String? season,
    String? image,
    DateTime? createdAt,
  }) =>
      ClothingItem(
        id: id ?? this.id,
        name: name ?? this.name,
        brand: brand ?? this.brand,
        category: category ?? this.category,
        season: season ?? this.season,
        image: image ?? this.image,
        createdAt: createdAt ?? this.createdAt,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'brand': brand,
        'category': category,
        'season': season,
        'image': image,
        'created_at': createdAt.toIso8601String(),
      };

  factory ClothingItem.fromJson(Map<String, dynamic> json) => ClothingItem(
        id: json['id'] as String,
        name: json['name'] as String,
        brand: (json['brand'] as String?) ?? '',
        category: (json['category'] as String?) ?? '上衣',
        season: (json['season'] as String?) ?? '春季',
        image: (json['image'] as String?) ?? '',
        createdAt: DateTime.tryParse(json['created_at'] as String? ?? '') ??
            DateTime.now(),
      );

  String get searchText => '$category $name $brand $season';
}
