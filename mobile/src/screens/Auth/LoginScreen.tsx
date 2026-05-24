import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView } from 'react-native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AuthStackParamList } from '../../navigation/AppNavigator';
import Input from '../../components/common/Input';
import Button from '../../components/common/Button';
import { lightColors } from '../../theme';
import { useAuth } from '../../hooks/useAuth';

type LoginScreenNavigationProp = NativeStackNavigationProp<AuthStackParamList, 'Login'>;

interface Props {
  navigation: LoginScreenNavigationProp;
}

// Helper to read FastAPI 422 Validation Errors or standard errors
const getErrorMessage = (err: any, fallback: string) => {
  if (err.response?.data?.detail) {
    const detail = err.response.data.detail;
    // If it's a FastAPI 422 validation error array
    if (Array.isArray(detail)) {
      return detail.map((e: any) => e.msg).join('. ');
    }
    // If it's a standard string error
    return detail;
  }
  return fallback;
};

export default function LoginScreen({ navigation }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { login } = useAuth();

  const handleLogin = async () => {
    if (!email || !password) {
      setError('Please fill in all fields');
      return;
    }
    setLoading(true);
    setError('');
    
    try {
      // .trim() removes accidental spaces from mobile keyboards
      await login(email.trim(), password);
    } catch (err: any) {
      const msg = getErrorMessage(err, 'Invalid email or password');
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Welcome Back</Text>
      <Text style={styles.subtitle}>Sign in to continue studying</Text>

      <View style={styles.form}>
        <Input
          label="Email"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
          keyboardType="email-address"
          autoCapitalize="none"
        />
        <Input
          label="Password"
          value={password}
          onChangeText={setPassword}
          placeholder="Your password"
          secureTextEntry
        />
        
        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        <Button title="Sign In" onPress={handleLogin} loading={loading} />
      </View>

      <TouchableOpacity onPress={() => navigation.navigate('Register')}>
        <Text style={styles.footerText}>
          Don't have an account? <Text style={styles.link}>Sign Up</Text>
        </Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    backgroundColor: lightColors.background,
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: lightColors.textPrimary,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: lightColors.textSecondary,
    marginBottom: 32,
  },
  form: {
    marginBottom: 24,
  },
  errorText: {
    color: lightColors.error,
    textAlign: 'center',
    marginTop: 8,
    marginBottom: 8,
    fontSize: 14,
  },
  footerText: {
    textAlign: 'center',
    color: lightColors.textSecondary,
    fontSize: 14,
  },
  link: {
    color: lightColors.primary,
    fontWeight: '600',
  },
});