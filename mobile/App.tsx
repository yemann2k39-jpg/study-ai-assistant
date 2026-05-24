// ============================================
// App Entry Point — mobile/App.tsx
// ============================================

import { StatusBar } from "expo-status-bar";
import { StyleSheet, Text, View } from "react-native";
import { lightColors } from "./src/theme";

export default function App() {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>AI Study Assistant</Text>
      <Text style={styles.subtitle}>Setup complete ✅</Text>
      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: lightColors.background,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    fontSize: 28,
    fontWeight: "bold",
    color: lightColors.primary,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: lightColors.textSecondary,
  },
});