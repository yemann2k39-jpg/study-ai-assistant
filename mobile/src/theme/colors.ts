// ============================================
// Color Theme — mobile/src/theme/colors.ts
// ============================================
// Centralized color palette for the entire app.
// Supports both light and dark mode.
// Using these constants ensures UI consistency.

export const lightColors = {
  // Primary brand
  primary: "#6C5CE7",       // Purple — main brand color
  primaryLight: "#A29BFE",  // Lighter purple for hover/disabled states

  // Backgrounds
  background: "#FFFFFF",
  backgroundSecondary: "#F8F9FA",
  backgroundTertiary: "#F1F3F5",

  // Text
  textPrimary: "#212529",
  textSecondary: "#868E96",
  textTertiary: "#ADB5BD",

  // Borders
  border: "#DEE2E6",
  borderLight: "#E9ECEF",

  // Status
  success: "#51CF66",
  warning: "#FCC419",
  error: "#FF6B6B",
  info: "#339AF0",

  // Chat bubbles
  userBubble: "#6C5CE7",
  assistantBubble: "#F1F3F5",
  userBubbleText: "#FFFFFF",
  assistantBubbleText: "#212529",

  // Input
  inputBackground: "#F1F3F5",
  inputBorder: "#DEE2E6",
  inputFocused: "#6C5CE7",
};

export const darkColors = {
  // Primary brand
  primary: "#A29BFE",
  primaryLight: "#6C5CE7",

  // Backgrounds
  background: "#1A1A2E",
  backgroundSecondary: "#16213E",
  backgroundTertiary: "#0F3460",

  // Text
  textPrimary: "#E9ECEF",
  textSecondary: "#868E96",
  textTertiary: "#495057",

  // Borders
  border: "#2D3436",
  borderLight: "#636E72",

  // Status
  success: "#51CF66",
  warning: "#FCC419",
  error: "#FF6B6B",
  info: "#339AF0",

  // Chat bubbles
  userBubble: "#6C5CE7",
  assistantBubble: "#16213E",
  userBubbleText: "#FFFFFF",
  assistantBubbleText: "#E9ECEF",

  // Input
  inputBackground: "#16213E",
  inputBorder: "#2D3436",
  inputFocused: "#A29BFE",
};

// Type for color theme
export type ColorTheme = typeof lightColors;