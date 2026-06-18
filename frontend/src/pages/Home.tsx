import { useState } from 'react';

import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonInput,
  IonButton,
  IonText,
  IonGrid,
  IonRow,
  IonCol,
  IonSpinner
} from '@ionic/react';

import { saveTokens } from '../services/api';

const API_BASE_URL = 'http://127.0.0.1:8000';

const Home: React.FC = () => {
  const [mode, setMode] = useState<'login' | 'register'>('login');

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const validate = () => {
    if (mode === 'register' && !firstName.trim()) {
      return 'First name is required.';
    }

    if (mode === 'register' && !lastName.trim()) {
      return 'Last name is required.';
    }

    if (!email.trim()) {
      return 'Email is required.';
    }

    if (!password.trim()) {
      return 'Password is required.';
    }

    return '';
  };

  const register = async () => {
    const response = await fetch(`${API_BASE_URL}/register`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        first_name: firstName,
        last_name: lastName,
        email,
        password
      })
    });

    const data = await response.json();

    if (!response.ok || data.error) {
      throw new Error(data.error || data.detail || 'Registration failed.');
    }

    setMode('login');
    setMessage('Registration successful. Please log in.');
  };

  const login = async () => {
    const response = await fetch(`${API_BASE_URL}/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        email,
        password
      })
    });

    const data = await response.json();

    if (!response.ok || data.error) {
      throw new Error(data.error || data.detail || 'Login failed.');
    }

    saveTokens(
      data.access_token,
      data.refresh_token
    );

    window.location.href = '/dashboard';
  };

  const submit = async () => {
    const validationError = validate();

    if (validationError) {
      setMessage(validationError);
      return;
    }

    try {
      setLoading(true);
      setMessage('');

      if (mode === 'register') {
        await register();
      } else {
        await login();
      }
    } catch (error: any) {
      setMessage(error.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonTitle>AI Tax Strategy Platform</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent className="ion-padding">
        <IonGrid>
          <IonRow className="ion-justify-content-center">
            <IonCol size="12" sizeMd="6" sizeLg="4">
              <IonCard>
                <IonCardHeader>
                  <IonCardTitle>
                    {mode === 'login' ? 'Login' : 'Create Account'}
                  </IonCardTitle>
                </IonCardHeader>

                <IonCardContent>
                  {message && (
                    <IonText color={message.toLowerCase().includes('successful') ? 'success' : 'danger'}>
                      <p>{message}</p>
                    </IonText>
                  )}

                  {mode === 'register' && (
                    <>
                      <IonInput
                        label="First Name"
                        labelPlacement="stacked"
                        value={firstName}
                        onIonInput={(e) => setFirstName(e.detail.value!)}
                      />

                      <IonInput
                        label="Last Name"
                        labelPlacement="stacked"
                        value={lastName}
                        onIonInput={(e) => setLastName(e.detail.value!)}
                      />
                    </>
                  )}

                  <IonInput
                    label="Email"
                    labelPlacement="stacked"
                    type="email"
                    value={email}
                    onIonInput={(e) => setEmail(e.detail.value!)}
                  />

                  <IonInput
                    label="Password"
                    labelPlacement="stacked"
                    type="password"
                    value={password}
                    onIonInput={(e) => setPassword(e.detail.value!)}
                  />

                  <br />

                  <IonButton
                    expand="block"
                    onClick={submit}
                    disabled={loading}
                  >
                    {loading ? <IonSpinner /> : mode === 'login' ? 'Login' : 'Register'}
                  </IonButton>

                  <IonButton
                    expand="block"
                    fill="clear"
                    onClick={() => {
                      setMode(mode === 'login' ? 'register' : 'login');
                      setMessage('');
                    }}
                  >
                    {mode === 'login'
                      ? 'Need an account? Register'
                      : 'Already have an account? Login'}
                  </IonButton>
                </IonCardContent>
              </IonCard>
            </IonCol>
          </IonRow>
        </IonGrid>
      </IonContent>
    </IonPage>
  );
};

export default Home;
