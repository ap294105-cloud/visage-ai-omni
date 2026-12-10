import React, { useEffect, useRef, useState } from 'react';
import { StyleSheet, Text, View, SafeAreaView, ScrollView, Image, ActivityIndicator, TouchableOpacity, TextInput, Platform } from 'react-native';
import { useRouter } from 'expo-router';

const API_BASE = (process.env.EXPO_PUBLIC_API_URL || 'https://visage-backend.onrender.com').replace(/\/+$/, '');
const API_URL = `${API_BASE}/api/v2/admin/records`;
const ADMIN_ID = process.env.EXPO_PUBLIC_ADMIN_ID;
const ADMIN_PASSWORD = process.env.EXPO_PUBLIC_ADMIN_PASSWORD;

function formatTimestamp(ts?: string): string {
  if (!ts) return 'N/A';
  const date = new Date(ts);
  if (Number.isNaN(date.getTime())) return 'N/A';
  return `${date.toLocaleTimeString()} | ${date.toLocaleDateString()}`;
}

export default function AdminDashboard() {
  const router = useRouter();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [inputId, setInputId] = useState('');
  const [inputPass, setInputPass] = useState('');
  const [loginError, setLoginError] = useState('');
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const manualRefreshControllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      manualRefreshControllerRef.current?.abort();
    };
  }, []);

  const fetchRecords = async (externalSignal?: AbortSignal) => {
    const validExternalSignal =
      externalSignal && typeof externalSignal.addEventListener === 'function' ? externalSignal : undefined;

    if (!validExternalSignal) {
      manualRefreshControllerRef.current?.abort();
    }

    setLoading(true);
    setError('');
    const controller = new AbortController();
    if (!validExternalSignal) {
      manualRefreshControllerRef.current = controller;
    }

    let timedOut = false;
    const timeoutId = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, 10000);
    const onExternalAbort = () => controller.abort();
    validExternalSignal?.addEventListener('abort', onExternalAbort);

    try {
      const res = await fetch(API_URL, {
        headers: { 'Bypass-Tunnel-Reminder': 'true' },
        signal: controller.signal,
      });
      if (!res.ok) throw new Error('Failed to fetch admin records');
      const json = await res.json();
      if (!controller.signal.aborted) {
        setRecords(json.data || []);
      }
    } catch (err: any) {
      if (err?.name === 'AbortError') {
        if (timedOut && !validExternalSignal?.aborted) {
          setError('Request timed out while fetching admin records');
        }
      } else {
        setError(err.message || 'Network error');
      }
    } finally {
      clearTimeout(timeoutId);
      validExternalSignal?.removeEventListener('abort', onExternalAbort);
      const isLatestManual = !validExternalSignal && manualRefreshControllerRef.current === controller;
      if (isLatestManual) {
        manualRefreshControllerRef.current = null;
      }
      if ((validExternalSignal && !validExternalSignal.aborted) || (isLatestManual && (!controller.signal.aborted || timedOut))) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    if (Platform.OS === 'web' && typeof window !== 'undefined' && ADMIN_ID && ADMIN_PASSWORD) {
      try {
        const stored = window.localStorage.getItem('adminLoggedIn');
        if (stored === 'true') {
          setIsLoggedIn(true);
        }
      } catch {
        // Ignore storage errors in restricted browsing contexts
      }
    }
  }, []);

  const handleLogin = () => {
    if (!ADMIN_ID || !ADMIN_PASSWORD) {
      setLoginError('ADMIN CREDENTIALS NOT CONFIGURED');
      return;
    }
    if (inputId.trim() === ADMIN_ID && inputPass === ADMIN_PASSWORD) {
      setIsLoggedIn(true);
      if (Platform.OS === 'web' && typeof window !== 'undefined') {
        try {
          window.localStorage.setItem('adminLoggedIn', 'true');
        } catch {
          // Ignore storage errors in restricted browsing contexts
        }
      }
      setLoginError('');
    } else {
      setLoginError('INVALID CREDENTIALS');
    }
  };

  const handleLogout = () => {
    setIsLoggedIn(false);
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      try {
        window.localStorage.removeItem('adminLoggedIn');
      } catch {
        // Ignore storage errors in restricted browsing contexts
      }
    }
  };

  useEffect(() => {
    if (!isLoggedIn) return;
    const controller = new AbortController();
    fetchRecords(controller.signal);
    return () => controller.abort();
  }, [isLoggedIn]);

  if (!isLoggedIn) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.loginWrapper}>
          <View style={styles.loginCard}>
            <Text style={styles.loginTitle}>RESTRICTED ACCESS</Text>
            <Text style={styles.loginSubtitle}>Admin Authentication Required</Text>
            
            <TextInput
              style={styles.input}
              placeholder="Admin ID"
              placeholderTextColor="rgba(255,255,255,0.3)"
              value={inputId}
              onChangeText={setInputId}
            />
            <TextInput
              style={styles.input}
              placeholder="Password"
              placeholderTextColor="rgba(255,255,255,0.3)"
              secureTextEntry
              value={inputPass}
              onChangeText={setInputPass}
            />
            
            {loginError ? <Text style={styles.loginError}>{loginError}</Text> : null}
            
            <TouchableOpacity style={styles.loginBtn} onPress={handleLogin}>
              <Text style={styles.loginBtnText}>AUTHENTICATE</Text>
            </TouchableOpacity>
          </View>
        </View>
      </SafeAreaView>
    );
  }

  const handleCardPress = (r: any) => {
    const metricsPayload = {
      vitals_ai: r.vitals_ai,
      empathic_ai: r.empathic_ai,
      dermal_health: r.dermal_health
    };
    router.push({
      pathname: '/result',
      params: {
        metrics: JSON.stringify(metricsPayload),
        subjectId: r.user_id,
        fullName: r.full_name,
        age: r.age,
        gender: r.gender,
        fromAdmin: 'true'
      }
    });
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View style={{ flex: 1 }}>
          <Text style={styles.headerTitle}>Welcome ADITYA PANDEY</Text>
          <Text style={styles.headerSubtitle}>Subject Intelligence Database</Text>
        </View>
        <View style={{ flexDirection: 'row', alignItems: 'center' }}>
          <TouchableOpacity
            style={[styles.refreshBtn, { marginRight: 12, opacity: loading ? 0.5 : 1 }]}
            onPress={() => fetchRecords()}
            disabled={loading}
          >
            <Text style={styles.refreshText}>{loading ? 'REFRESHING...' : 'REFRESH'}</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.logoutBtn} onPress={handleLogout}>
            <Text style={styles.logoutText}>LOGOUT</Text>
          </TouchableOpacity>
        </View>
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color="#ffffff" />
          <Text style={styles.loadingText}>ACCESSING SECURE MAINFRAME...</Text>
        </View>
      ) : error ? (
        <View style={styles.center}>
          <Text style={styles.errorText}>[ERROR] {error}</Text>
        </View>
      ) : records.length === 0 ? (
        <View style={styles.center}>
          <Text style={styles.emptyText}>NO SUBJECT RECORDS FOUND</Text>
        </View>
      ) : (
        <ScrollView contentContainerStyle={styles.scrollContent}>
          {records.map((r, i) => {
            const stressIndex = r.vitals_ai?.stress_index;
            const dominantEmotion = r.empathic_ai?.dominant_emotion;
            const trustIndex = r.empathic_ai?.trust_index;
            const fitzpatrick = r.dermal_health?.fitzpatrick_type;
            const skinHex = r.dermal_health?.skin_tone_hex;

            return (
            <TouchableOpacity key={r.id ?? i} style={styles.card} onPress={() => handleCardPress(r)} activeOpacity={0.7}>
              <View style={styles.cardHeader}>
                <View>
                  <Text style={styles.recordId}>{r.user_id || 'UNKNOWN'}</Text>
                  <Text style={styles.recordName}>{r.full_name || 'UNKNOWN'} | AGE: {r.age || 'N/A'} | SEX: {r.gender?.toUpperCase() || 'N/A'}</Text>
                </View>
                <Text style={styles.recordTime}>
                  {formatTimestamp(r.timestamp)}
                </Text>
              </View>

              <View style={styles.cardBody}>
                <View style={styles.imageWrapper}>
                  {r.image_base64 ? (
                    <Image 
                      source={{ uri: `data:image/jpeg;base64,${r.image_base64}` }} 
                      style={styles.image} 
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={styles.noImage}><Text style={styles.noImageText}>NO REF</Text></View>
                  )}
                  <View style={styles.imageOverlay} />
                </View>

                <View style={styles.metricsCol}>
                  {/* Vitals AI */}
                  <View style={styles.metricRow}>
                    <Text style={styles.metricLabel}>STRESS INDEX</Text>
                    <Text style={[styles.metricValue, { color: (stressIndex ?? 0) > 65 ? '#ef4444' : '#10b981' }]}>
                      {stressIndex ?? 'N/A'}/100
                    </Text>
                  </View>

                  {/* Empathic AI */}
                  <View style={styles.metricRow}>
                    <Text style={styles.metricLabel}>DOMINANT STATE</Text>
                    <Text style={styles.metricValue}>{dominantEmotion ? String(dominantEmotion).toUpperCase() : 'N/A'}</Text>
                  </View>
                  <View style={styles.metricRow}>
                    <Text style={styles.metricLabel}>TRUST INDEX</Text>
                    <Text style={[styles.metricValue, { color: (trustIndex ?? 100) < 50 ? '#ef4444' : '#3b82f6' }]}>
                      {trustIndex ?? 'N/A'}/100
                    </Text>
                  </View>

                  {/* Dermal AI */}
                  <View style={styles.metricRow}>
                    <Text style={styles.metricLabel}>FITZPATRICK</Text>
                    <Text style={styles.metricValue}>{fitzpatrick ? `TYPE ${fitzpatrick}` : 'N/A'}</Text>
                  </View>
                  <View style={styles.metricRow}>
                    <Text style={styles.metricLabel}>SKIN HEX</Text>
                    <View style={styles.hexBadge}>
                      <View style={[styles.hexColor, { backgroundColor: skinHex || '#333333' }]} />
                      <Text style={styles.hexText}>{skinHex || 'N/A'}</Text>
                    </View>
                  </View>

                </View>
              </View>
            </TouchableOpacity>
            );
          })}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#050505' },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255,255,255,0.1)',
    backgroundColor: '#0a0a0a'
  },
  headerTitle: { color: '#fff', fontSize: 20, fontWeight: '900', letterSpacing: 2 },
  headerSubtitle: { color: 'rgba(255,255,255,0.4)', fontSize: 10, letterSpacing: 1, marginTop: 4 },
  refreshBtn: {
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.2)',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 4
  },
  refreshText: { color: '#fff', fontSize: 10, fontWeight: 'bold', letterSpacing: 1 },
  logoutBtn: {
    backgroundColor: 'rgba(239, 68, 68, 0.1)',
    borderWidth: 1,
    borderColor: 'rgba(239, 68, 68, 0.3)',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 4
  },
  logoutText: { color: '#ef4444', fontSize: 10, fontWeight: 'bold', letterSpacing: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  loadingText: { color: 'rgba(255,255,255,0.5)', marginTop: 16, fontSize: 12, letterSpacing: 2 },
  errorText: { color: '#ef4444', fontSize: 14, fontWeight: 'bold', letterSpacing: 1 },
  emptyText: { color: 'rgba(255,255,255,0.3)', fontSize: 14, letterSpacing: 2 },
  scrollContent: { padding: 16 },
  
  card: {
    backgroundColor: 'rgba(255,255,255,0.03)',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.05)',
    borderRadius: 8,
    marginBottom: 16,
    overflow: 'hidden'
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 10,
    backgroundColor: 'rgba(255,255,255,0.02)',
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255,255,255,0.05)'
  },
  recordId: { color: '#fff', fontSize: 12, fontWeight: 'bold', letterSpacing: 1 },
  recordName: { color: 'rgba(255,255,255,0.6)', fontSize: 10, letterSpacing: 1, marginTop: 4, textTransform: 'uppercase' },
  recordTime: { color: 'rgba(255,255,255,0.4)', fontSize: 10, letterSpacing: 1 },
  cardBody: {
    flexDirection: 'row',
    padding: 16,
  },
  imageWrapper: {
    width: 100,
    height: 120,
    borderRadius: 6,
    overflow: 'hidden',
    backgroundColor: '#000',
    marginRight: 16,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.1)',
    position: 'relative'
  },
  image: { width: '100%', height: '100%' },
  imageOverlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(16, 185, 129, 0.1)', // Slight green medical tint
  },
  noImage: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  noImageText: { color: 'rgba(255,255,255,0.2)', fontSize: 10, letterSpacing: 1 },
  metricsCol: { flex: 1, justifyContent: 'space-between' },
  metricRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  metricLabel: { color: 'rgba(255,255,255,0.5)', fontSize: 10, fontWeight: 'bold', letterSpacing: 1 },
  metricValue: { color: '#fff', fontSize: 12, fontWeight: '900', letterSpacing: 0.5 },
  hexBadge: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(0,0,0,0.5)', borderRadius: 4, paddingHorizontal: 4, paddingVertical: 2 },
  hexColor: { width: 8, height: 8, borderRadius: 4, marginRight: 6, borderWidth: 1, borderColor: 'rgba(255,255,255,0.2)' },
  hexText: { color: '#fff', fontSize: 10, fontFamily: 'monospace' },
  
  loginWrapper: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 20 },
  loginCard: { width: '100%', maxWidth: 400, backgroundColor: 'rgba(255,255,255,0.03)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.05)', borderRadius: 12, padding: 30 },
  loginTitle: { color: '#fff', fontSize: 24, fontWeight: '900', letterSpacing: 2, textAlign: 'center' },
  loginSubtitle: { color: 'rgba(255,255,255,0.4)', fontSize: 12, letterSpacing: 1, textAlign: 'center', marginTop: 8, marginBottom: 32 },
  input: { backgroundColor: 'rgba(0,0,0,0.5)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.1)', borderRadius: 8, color: '#fff', padding: 16, marginBottom: 16, fontSize: 16, letterSpacing: 1 },
  loginError: { color: '#ef4444', fontSize: 12, fontWeight: 'bold', letterSpacing: 1, textAlign: 'center', marginBottom: 16 },
  loginBtn: { backgroundColor: '#fff', padding: 16, borderRadius: 8, alignItems: 'center', marginTop: 8 },
  loginBtnText: { color: '#000', fontSize: 14, fontWeight: '900', letterSpacing: 2 }
});
