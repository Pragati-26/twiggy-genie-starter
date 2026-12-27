
import { useState } from 'react';
import axios from 'axios';
import { Utensils, Mail, Lock, User, MapPin, Sparkles } from 'lucide-react';
import './AuthScreen.css';

const BACKEND_URL =
  import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000';

function AuthScreen({ onLogin }) {
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    city: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const updateField = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const endpoint =
        mode === 'signup' ? '/api/auth/signup' : '/api/auth/login';

      const payload =
        mode === 'signup'
          ? form
          : { email: form.email, password: form.password };

      const response = await axios.post(
        `${BACKEND_URL}${endpoint}`,
        payload
      );

      onLogin(response.data.token, response.data.user);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Something went wrong. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="auth-logo">
            <Utensils size={27} />
          </div>
          <h1>Twiggy Genie</h1>
          <p>Your personal AI food assistant</p>
        </div>

        <div className="auth-welcome">
          <Sparkles size={20} />
          <h2>
            {mode === 'login' ? 'Welcome back!' : 'Create your account'}
          </h2>
          <p>
            {mode === 'login'
              ? 'Log in to discover delicious food.'
              : 'Join Twiggy Genie and let the cravings begin.'}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          {mode === 'signup' && (
            <>
              <label>Full name</label>
              <div className="auth-input">
                <User size={18} />
                <input
                  name="name"
                  placeholder="Enter your name"
                  value={form.name}
                  onChange={updateField}
                  minLength={2}
                  maxLength={120}
                  required
                />
              </div>
            </>
          )}

          <label>Email address</label>
          <div className="auth-input">
            <Mail size={18} />
            <input
              type="email"
              name="email"
              placeholder="you@example.com"
              value={form.email}
              onChange={updateField}
              required
            />
          </div>

          <label>Password</label>
          <div className="auth-input">
            <Lock size={18} />
            <input
              type="password"
              name="password"
              placeholder="Minimum 8 characters"
              value={form.password}
              onChange={updateField}
              minLength={8}
              maxLength={128}
              required
            />
          </div>

          {mode === 'signup' && (
            <>
              <label>Your city</label>
              <div className="auth-input">
                <MapPin size={18} />
                <input
                  name="city"
                  placeholder="e.g. Nagpur"
                  value={form.city}
                  onChange={updateField}
                  minLength={2}
                  maxLength={80}
                  required
                />
              </div>
            </>
          )}

          {error && <div className="auth-error">{error}</div>}

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading
              ? 'Please wait...'
              : mode === 'login'
                ? 'Log In'
                : 'Create Account'}
          </button>
        </form>

        <div className="auth-switch">
          {mode === 'login' ? (
            <>
              Don't have an account?{' '}
              <button onClick={() => {
                setMode('signup');
                setError('');
              }}>
                Sign Up
              </button>
            </>
          ) : (
            <>
              Already have an account?{' '}
              <button onClick={() => {
                setMode('login');
                setError('');
              }}>
                Log In
              </button>
            </>
          )}
        </div>

        <div className="auth-footer">
          Delicious food is just a conversation away.
        </div>
      </div>
    </div>
  );
}

export default AuthScreen;
