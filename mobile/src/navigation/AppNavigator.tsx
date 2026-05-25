import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { lightColors } from '../theme';
import { useAuth } from '../hooks/useAuth';

import LoginScreen from '../screens/Auth/LoginScreen';
import RegisterScreen from '../screens/Auth/RegisterScreen';
import HomeScreen from '../screens/Home/HomeScreen';
import UploadScreen from '../screens/Upload/UploadScreen';
import ChatListScreen from '../screens/Chat/ChatListScreen';
import ChatDetailScreen from '../screens/Chat/ChatDetailScreen';
import NewChatScreen from '../screens/Chat/NewChatScreen';

export type AuthStackParamList = {
  Login: undefined;
  Register: undefined;
};

export type ChatStackParamList = {
  ChatList: undefined;
  ChatDetail: { sessionId: string; sessionTitle: string };
  NewChat: undefined;
};

export type MainTabParamList = {
  Home: undefined;
  Upload: undefined;
  ChatStack: undefined;
};

const AuthStack = createNativeStackNavigator<AuthStackParamList>();
const MainTab = createBottomTabNavigator<MainTabParamList>();
const ChatStack = createNativeStackNavigator<ChatStackParamList>();

function ChatNavigator() {
  return (
    <ChatStack.Navigator screenOptions={{ headerShown: false }}>
      <ChatStack.Screen name="ChatList" component={ChatListScreen} />
      <ChatStack.Screen name="ChatDetail" component={ChatDetailScreen} options={({ route }) => ({ headerShown: true, headerTitle: (route.params as any)?.sessionTitle || 'Chat' })} />
      <ChatStack.Screen name="NewChat" component={NewChatScreen} options={{ headerShown: true, headerTitle: 'New Chat' }} />
    </ChatStack.Navigator>
  );
}

function AuthNavigator() {
  return (
    <AuthStack.Navigator screenOptions={{ headerShown: false }}>
      <AuthStack.Screen name="Login" component={LoginScreen} />
      <AuthStack.Screen name="Register" component={RegisterScreen} />
    </AuthStack.Navigator>
  );
}

function MainNavigator() {
  return (
    <MainTab.Navigator
      screenOptions={{
        headerShown: true,
        tabBarActiveTintColor: lightColors.primary,
        tabBarInactiveTintColor: lightColors.textSecondary,
        tabBarStyle: { paddingBottom: 5, height: 60 },
        headerTitleStyle: { fontWeight: 'bold' },
      }}
    >
      <MainTab.Screen name="Home" component={HomeScreen} options={{ tabBarLabel: 'Documents', headerTitle: 'My PDFs' }} />
      <MainTab.Screen name="Upload" component={UploadScreen} options={{ tabBarLabel: 'Upload', headerTitle: 'Upload PDF' }} />
      <MainTab.Screen name="ChatStack" component={ChatNavigator} options={{ tabBarLabel: 'Chats', headerShown: false }} />
    </MainTab.Navigator>
  );
}

export default function AppNavigator() {
  const { user, isLoading } = useAuth();
  if (isLoading) return null;
  return (
    <NavigationContainer>
      {user ? <MainNavigator /> : <AuthNavigator />}
    </NavigationContainer>
  );
}