import React, { useState, useEffect } from 'react';
import { StyleSheet, Text, View, TouchableOpacity, Alert, TextInput, ActivityIndicator } from 'react-native';
import { Camera, CameraView } from 'expo-camera';
import * as SecureStore from 'expo-secure-store';
import { StatusBar } from 'expo-status-bar';

// Render.com URL'ingizni qo'ying:
// const API_URL = 'https://smartlibrary-xyz.onrender.com/api';  // ← Render.com
// const API_URL = 'http://192.168.1.100:8000/api';  // ← Lokal test (kompyuter IP)
const API_URL = 'https://smartlibrary.example.com/api';  // ← O'zgartiring!

export default function App() {
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [hasPermission, setHasPermission] = useState(null);
  
  // Login form
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loginLoading, setLoginLoading] = useState(false);

  useEffect(() => {
    // Token tekshirish
    SecureStore.getItemAsync('token').then((t) => {
      if (t) setToken(t);
      setLoading(false);
    });
    
    // Kamera ruxsati so'rash
    (async () => {
      const { status } = await Camera.requestCameraPermissionsAsync();
      setHasPermission(status === 'granted');
    })();
  }, []);

  const handleLogin = async () => {
    if (!username.trim() || !password.trim()) {
      Alert.alert('Xato', 'Login va parolni kiriting');
      return;
    }

    setLoginLoading(true);
    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: username.trim(), password }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Login xato');
      }

      await SecureStore.setItemAsync('token', data.token);
      setToken(data.token);
      Alert.alert('✅ Muvaffaqiyatli', `Xush kelibsiz, ${data.user.full_name}!`);
    } catch (e) {
      Alert.alert('❌ Xato', e.message);
    } finally {
      setLoginLoading(false);
    }
  };

  const handleLogout = async () => {
    await SecureStore.deleteItemAsync('token');
    setToken(null);
    setUsername('');
    setPassword('');
  };

  const handleBarCodeScanned = async ({ type, data }) => {
    if (!scanning) return;
    setScanning(false);

    // ISBN tekshirish (EAN-13 yoki EAN-10)
    const isbn = data.replace(/[^0-9X]/gi, '');
    if (isbn.length !== 10 && isbn.length !== 13) {
      Alert.alert('⚠️ Xato', `Bu ISBN emas: ${data}`, [
        { text: 'Qayta urinish', onPress: () => setScanning(true) },
        { text: 'Bekor qilish' },
      ]);
      return;
    }

    try {
      const response = await fetch(`${API_URL}/library/scan-isbn`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Token ${token}`,
        },
        body: JSON.stringify({ isbn }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Server xato');
      }

      Alert.alert(
        '✅ Yuborildi!',
        `ISBN: ${isbn}\n\nDesktop kompyuterda kutubxonachi navbatdan ko'radi va kitob malumotlarini to'ldiradi.`,
        [
          { text: 'Yana skaner qilish', onPress: () => setScanning(true) },
          { text: 'Yopish' },
        ]
      );
    } catch (e) {
      Alert.alert('❌ Xato', e.message, [
        { text: 'Qayta urinish', onPress: () => setScanning(true) },
        { text: 'Bekor qilish' },
      ]);
    }
  };

  if (loading) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" color="#007bff" />
      </View>
    );
  }

  // Login ekrani
  if (!token) {
    return (
      <View style={styles.container}>
        <StatusBar style="auto" />
        <Text style={styles.title}>📚 SmartLibrary</Text>
        <Text style={styles.subtitle}>Kutubxonachi uchun ISBN skaner</Text>

        <View style={styles.form}>
          <TextInput
            style={styles.input}
            placeholder="Login (chl145.kutubxonachi1)"
            value={username}
            onChangeText={setUsername}
            autoCapitalize="none"
            autoCorrect={false}
          />
          <TextInput
            style={styles.input}
            placeholder="Parol"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
          />
          <TouchableOpacity
            style={[styles.button, styles.buttonPrimary]}
            onPress={handleLogin}
            disabled={loginLoading}
          >
            {loginLoading ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <Text style={styles.buttonText}>Kirish</Text>
            )}
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  // Scanner ekrani
  if (scanning) {
    if (hasPermission === null) {
      return <View style={styles.container}><Text>Kamera ruxsati so'ralmoqda...</Text></View>;
    }
    if (hasPermission === false) {
      return (
        <View style={styles.container}>
          <Text style={{ textAlign: 'center', marginBottom: 20 }}>
            Kamera ruxsati berilmagan. Ilova sozlamalaridan yoqing.
          </Text>
          <TouchableOpacity style={styles.button} onPress={() => setScanning(false)}>
            <Text style={styles.buttonText}>Orqaga</Text>
          </TouchableOpacity>
        </View>
      );
    }

    return (
      <View style={{ flex: 1 }}>
        <CameraView
          style={{ flex: 1 }}
          onBarcodeScanned={handleBarCodeScanned}
          barcodeScannerSettings={{
            barcodeTypes: ['ean13', 'ean8'],
          }}
        >
          <View style={styles.scanOverlay}>
            <Text style={styles.scanText}>ISBN ni kameraga ko'rsating</Text>
            <View style={styles.scanBox} />
            <TouchableOpacity
              style={[styles.button, { marginTop: 40 }]}
              onPress={() => setScanning(false)}
            >
              <Text style={styles.buttonText}>Bekor qilish</Text>
            </TouchableOpacity>
          </View>
        </CameraView>
      </View>
    );
  }

  // Asosiy ekran
  return (
    <View style={styles.container}>
      <StatusBar style="auto" />
      <Text style={styles.title}>📚 SmartLibrary</Text>
      <Text style={styles.subtitle}>ISBN Skaner</Text>

      <TouchableOpacity
        style={[styles.button, styles.buttonPrimary, { marginTop: 40 }]}
        onPress={() => setScanning(true)}
      >
        <Text style={styles.buttonText}>📷 ISBN Skaner qilish</Text>
      </TouchableOpacity>

      <TouchableOpacity style={[styles.button, { marginTop: 20 }]} onPress={handleLogout}>
        <Text style={styles.buttonText}>Chiqish</Text>
      </TouchableOpacity>

      <View style={{ marginTop: 60, padding: 20 }}>
        <Text style={{ color: '#666', textAlign: 'center', marginBottom: 10 }}>
          ℹ️ Qanday ishlaydi?
        </Text>
        <Text style={{ color: '#999', fontSize: 13, textAlign: 'center', lineHeight: 20 }}>
          1. "ISBN Skaner qilish" ni bosing{'\n'}
          2. Kitobning ISBN barkodini kameraga ko'rsating{'\n'}
          3. Skaner avtomatik o'qiydi va serverga yuboradi{'\n'}
          4. Desktop kompyuterda kutubxonachi malumotlarni to'ldiradi
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: '#666',
    marginBottom: 20,
  },
  form: {
    width: '100%',
    maxWidth: 400,
    marginTop: 20,
  },
  input: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    padding: 12,
    marginBottom: 12,
    fontSize: 16,
  },
  button: {
    backgroundColor: '#6c757d',
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
    minWidth: 200,
  },
  buttonPrimary: {
    backgroundColor: '#007bff',
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  scanOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  scanText: {
    color: '#fff',
    fontSize: 18,
    marginBottom: 20,
    textAlign: 'center',
  },
  scanBox: {
    width: 250,
    height: 250,
    borderWidth: 3,
    borderColor: '#fff',
    borderRadius: 12,
  },
});
