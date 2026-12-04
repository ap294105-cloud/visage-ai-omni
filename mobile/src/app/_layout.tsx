import { Stack } from 'expo-router';

export default function Layout() {
  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Screen name="index" />
      <Stack.Screen name="scan" />
      <Stack.Screen name="capture" />
      <Stack.Screen name="result" />
      <Stack.Screen name="admin" />
      <Stack.Screen name="explore" />
    </Stack>
  );
}
