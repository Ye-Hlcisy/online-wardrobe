class User {
  final String username;
  final String passwordHash;
  final String role;
  final DateTime createdAt;

  const User({
    required this.username,
    required this.passwordHash,
    this.role = 'user',
    required this.createdAt,
  });

  bool get isAdmin => role == 'admin';

  Map<String, dynamic> toJson() => {
        'username': username,
        'password': passwordHash,
        'role': role,
        'created_at': createdAt.toIso8601String(),
      };

  factory User.fromJson(Map<String, dynamic> json) => User(
        username: json['username'] as String,
        passwordHash: json['password'] as String,
        role: (json['role'] as String?) ?? 'user',
        createdAt: DateTime.tryParse(json['created_at'] as String? ?? '') ??
            DateTime.now(),
      );
}
