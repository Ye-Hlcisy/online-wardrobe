import 'package:flutter/material.dart';

class ThemeColors {
  final Color bg;
  final Color card;
  final Color accent;
  final Color accent2;
  final Color text;
  final Color sub;
  final Color line;
  final Color red;
  final Color green;
  final Color ai;
  final Color aiLight;
  final Color online;
  final Color offline;
  final Color dialogBg;

  const ThemeColors({
    required this.bg,
    required this.card,
    required this.accent,
    required this.accent2,
    required this.text,
    required this.sub,
    required this.line,
    required this.red,
    required this.green,
    required this.ai,
    required this.aiLight,
    required this.online,
    required this.offline,
    required this.dialogBg,
  });
}

const Map<String, ThemeColors> themes = {
  '莫兰迪': ThemeColors(
    bg: Color(0xFFE8E0D9),
    card: Color(0xFFF5F2EE),
    accent: Color(0xFF9B8E82),
    accent2: Color(0xFF7B6E63),
    text: Color(0xFF4A4440),
    sub: Color(0xFF948C85),
    line: Color(0xFFD4CCC3),
    red: Color(0xFFC49B9B),
    green: Color(0xFF8BA88E),
    ai: Color(0xFF8B8EA8),
    aiLight: Color(0xFFE8E7F0),
    online: Color(0xFF8BA88E),
    offline: Color(0xFFB8B0A8),
    dialogBg: Color(0xFFF5F2EE),
  ),
  '奶油粉': ThemeColors(
    bg: Color(0xFFFFF7F9),
    card: Color(0xFFFFFFFF),
    accent: Color(0xFFFFA8BB),
    accent2: Color(0xFFFF88A0),
    text: Color(0xFF4A3942),
    sub: Color(0xFFB89CA7),
    line: Color(0xFFFFE6ED),
    red: Color(0xFFFF6B81),
    green: Color(0xFF88D8B0),
    ai: Color(0xFFB4A2FF),
    aiLight: Color(0xFFF3EFFF),
    online: Color(0xFF72D1A8),
    offline: Color(0xFFC9C9C9),
    dialogBg: Color(0xFFFFF5FC),
  ),
  '深色': ThemeColors(
    bg: Color(0xFF2D2A35),
    card: Color(0xFF38354A),
    accent: Color(0xFF7B8EC8),
    accent2: Color(0xFF9BACE0),
    text: Color(0xFFE0DEE8),
    sub: Color(0xFF9895A8),
    line: Color(0xFF454258),
    red: Color(0xFFE08080),
    green: Color(0xFF80B898),
    ai: Color(0xFF7B8EC8),
    aiLight: Color(0xFF353248),
    online: Color(0xFF80B898),
    offline: Color(0xFF555560),
    dialogBg: Color(0xFF38354A),
  ),
  '清新绿': ThemeColors(
    bg: Color(0xFFEEF5F0),
    card: Color(0xFFFFFFFF),
    accent: Color(0xFF7DAA8B),
    accent2: Color(0xFF5C8A6E),
    text: Color(0xFF3D4A40),
    sub: Color(0xFF8AA090),
    line: Color(0xFFD8E8DC),
    red: Color(0xFFD08880),
    green: Color(0xFF78B088),
    ai: Color(0xFF8B9EC8),
    aiLight: Color(0xFFEDF0F8),
    online: Color(0xFF78B088),
    offline: Color(0xFFB0B8B0),
    dialogBg: Color(0xFFF5FAF6),
  ),
};
