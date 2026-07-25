class AppConfig {
  String apiBase;
  String apiKey;
  String model;
  String embeddingModel;

  AppConfig({
    this.apiBase = '',
    this.apiKey = '',
    this.model = 'gpt-4o-mini',
    this.embeddingModel = 'text-embedding-3-small',
  });

  bool get isConfigured => apiBase.isNotEmpty && apiKey.isNotEmpty;

  Map<String, String> toJson() => {
        'api_base': apiBase,
        'api_key': apiKey,
        'model': model,
        'embedding_model': embeddingModel,
      };

  factory AppConfig.fromJson(Map<String, String> json) => AppConfig(
        apiBase: json['api_base'] ?? '',
        apiKey: json['api_key'] ?? '',
        model: json['model'] ?? 'gpt-4o-mini',
        embeddingModel: json['embedding_model'] ?? 'text-embedding-3-small',
      );

  AppConfig copyWith({
    String? apiBase,
    String? apiKey,
    String? model,
    String? embeddingModel,
  }) =>
      AppConfig(
        apiBase: apiBase ?? this.apiBase,
        apiKey: apiKey ?? this.apiKey,
        model: model ?? this.model,
        embeddingModel: embeddingModel ?? this.embeddingModel,
      );
}
