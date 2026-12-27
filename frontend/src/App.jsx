
import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import {
  Sparkles,
  ShoppingBag,
  Send,
  Utensils,
  MapPin,
  ChevronRight,
  LoaderCircle,
  Package,
  RefreshCw,
  CheckCircle2,
  Clock,
  Truck
} from 'lucide-react';

import './App.css';
import AuthScreen from './AuthScreen';
import LocationModal from './LocationModal';

const API_URL =
  import.meta.env.VITE_AGENT_API_URL || 'http://127.0.0.1:8002';

const BACKEND_URL =
  import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000';

const EMPTY_CART = {
  items: [],
  total: 0,
  item_count: 0
};

function App() {
  const [message, setMessage] = useState('');
  const [token, setToken] = useState('');
  const [user, setUser] = useState(null);

  const [showLocationModal, setShowLocationModal] = useState(false);

  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [cart, setCart] = useState(EMPTY_CART);
  const [cartLoading, setCartLoading] = useState(false);

  // Order tracking state
  const [order, setOrder] = useState(null);
  const [orderLoading, setOrderLoading] = useState(false);
  const [orderError, setOrderError] = useState('');
  const [orderId, setOrderId] = useState('8');

  // Fetch authenticated user's cart
  const fetchCart = useCallback(async () => {
    const currentToken = token.trim();

    if (!currentToken) {
      setCart(EMPTY_CART);
      return;
    }

    setCartLoading(true);

    try {
      const response = await axios.get(
        `${BACKEND_URL}/api/cart`,
        {
          headers: {
            Authorization: `Bearer ${currentToken}`
          }
        }
      );

      setCart({
        items: response.data.items || [],
        total: response.data.total || 0,
        item_count: response.data.item_count || 0
      });

    } catch (err) {
      console.error(
        'Cart loading failed:',
        err.response?.data || err.message
      );

      setError(
        'Unable to refresh your cart. Please check your backend connection.'
      );

    } finally {
      setCartLoading(false);
    }
  }, [token]);

  // Fetch order details
  const fetchOrder = useCallback(async () => {
    const currentToken = token.trim();

    if (!currentToken || !orderId.trim()) {
      setOrder(null);
      return;
    }

    setOrderLoading(true);
    setOrderError('');

    try {
      const response = await axios.get(
        `${BACKEND_URL}/api/orders/${orderId}`,
        {
          headers: {
            Authorization: `Bearer ${currentToken}`
          }
        }
      );

      setOrder(response.data);

    } catch (err) {
      setOrder(null);

      setOrderError(
        err.response?.data?.detail ||
        'Unable to load order details.'
      );

    } finally {
      setOrderLoading(false);
    }
  }, [token, orderId]);

  // Refresh cart when token changes
  useEffect(() => {
    setCart(EMPTY_CART);

    if (token.trim()) {
      fetchCart();
    }
  }, [token, fetchCart]);

  // Refresh order when token or order ID changes
  useEffect(() => {
    setOrder(null);

    if (token.trim() && orderId.trim()) {
      fetchOrder();
    }
  }, [token, orderId, fetchOrder]);

  // Automatically refresh order every 10 seconds
  useEffect(() => {
    if (!token.trim() || !orderId.trim()) return;

    const interval = setInterval(() => {
      fetchOrder();
    }, 10000);

    return () => clearInterval(interval);
  }, [token, orderId, fetchOrder]);

  // Send message to AI agent
  const sendMessage = async (text = message) => {
    const userMessage = text.trim();
    const currentToken = token.trim();

    if (!userMessage || loading) return;

    if (!currentToken) {
      setError('Please log in first.');
      return;
    }

    setError('');
    setMessage('');

    setMessages(prev => [
      ...prev,
      {
        role: 'user',
        content: userMessage
      }
    ]);

    setLoading(true);

    try {
      const response = await axios.post(
        `${API_URL}/chat`,
        {
          message: userMessage
        },
        {
          headers: {
            Authorization: `Bearer ${currentToken}`,
            'Content-Type': 'application/json'
          }
        }
      );

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: response.data.response,
          toolCalls: Array.isArray(response.data.tool_calls)
            ? response.data.tool_calls
            : []
        }
      ]);

    } catch (err) {
      const errorMessage =
        err.response?.data?.detail ||
        'Unable to connect to Twiggy Genie. Check that the API is running.';

      setError(errorMessage);

    } finally {
      await fetchCart();
      setLoading(false);
    }
  };

  // Login and load user profile
  const handleLogin = async (newToken, userData) => {
    setToken(newToken);
    setUser(userData);
    setMessages([]);
    setError('');

    try {
      const response = await axios.get(
        `${BACKEND_URL}/api/me`,
        {
          headers: {
            Authorization: `Bearer ${newToken}`
          }
        }
      );

      setUser(response.data);

    } catch (err) {
      console.error(
        'Could not load user profile:',
        err.response?.data || err.message
      );
    }
  };

  // Logout
  const handleLogout = () => {
    setToken('');
    setUser(null);
    setMessages([]);
    setCart(EMPTY_CART);
    setOrder(null);
    setError('');
    setShowLocationModal(false);
  };

  // Show authentication screen
  if (!token) {
    return <AuthScreen onLogin={handleLogin} />;
  }

  return (
    <div className="app">

      {/* HEADER */}

      <header className="topbar">

        <div className="brand">

          <div className="brand-icon">
            <Utensils size={23} />
          </div>

          <div>
            <h1>Twiggy Genie</h1>
            <span>Your personal food assistant</span>
          </div>

        </div>

        <div className="header-right">

          {/* LOCATION BUTTON */}

          <button
            type="button"
            className="location"
            onClick={() => setShowLocationModal(true)}
          >
            <MapPin size={17} />

            <span>
              {user?.address || user?.city || 'Set delivery location'}
            </span>
          </button>

          <span className="user-greeting">
            Hi, {user?.name || 'there'}!
          </span>

          <button type="button" className="cart-button">
            <ShoppingBag size={19} />
            My Cart
            <span className="cart-count">
              {cart.item_count}
            </span>
          </button>

          <button
            type="button"
            className="logout-button"
            onClick={handleLogout}
          >
            Log Out
          </button>

        </div>

      </header>

      {/* LOCATION MODAL */}

      {showLocationModal && (
        <LocationModal
          token={token}
          currentUser={user}
          onClose={() => setShowLocationModal(false)}
          onSaved={(location) => {
            setUser(previous => ({
              ...previous,
              address: location.address,
              latitude: location.latitude,
              longitude: location.longitude
            }));

            setShowLocationModal(false);
          }}
        />
      )}

      {/* MAIN CONTENT */}

      <main className="main-layout">

        {/* CHAT PANEL */}

        <section className="chat-panel">

          <div className="chat-heading">

            <div>
              <span className="eyebrow">
                YOUR AI FOOD COMPANION
              </span>

              <h2>What are you craving today?</h2>

              <p>
                Tell me what you love. I'll find something delicious.
              </p>
            </div>

            <div className="ai-avatar">
              <Sparkles size={27} />
            </div>

          </div>

          {/* CHAT MESSAGES */}

          <div className="chat-area">

            {messages.length === 0 ? (

              <div className="welcome-card">

                <div className="welcome-icon">
                  <Sparkles size={25} />
                </div>

                <h3>Hello! Welcome to Twiggy Genie.</h3>

                <p>
                  I can help you discover restaurants, explore menus,
                  add food to your cart and place orders.
                </p>

                <div className="suggestions">

                  <button
                    onClick={() =>
                      sendMessage(
                        'Find vegetarian restaurants in Mumbai.'
                      )
                    }
                  >
                    Find vegetarian restaurants
                    <ChevronRight size={16} />
                  </button>

                  <button
                    onClick={() =>
                      sendMessage('Show me popular dishes.')
                    }
                  >
                    Explore popular dishes
                    <ChevronRight size={16} />
                  </button>

                  <button
                    onClick={() =>
                      sendMessage('Preview my current order.')
                    }
                  >
                    Preview my cart
                    <ChevronRight size={16} />
                  </button>

                </div>

              </div>

            ) : (

              <div className="message-list">

                {messages.map((msg, index) => (

                  <div
                    key={index}
                    className={`message-row ${msg.role}`}
                  >

                    {msg.role === 'assistant' && (
                      <div className="message-avatar">
                        <Sparkles size={17} />
                      </div>
                    )}

                    <div className="message-content">

                      <div className="message-bubble">

                        <ReactMarkdown>
                          {msg.content
                            ?.replace(/\\\*/g, '*')
                            ?.replace(/\\#/g, '#')
                            ?.replace(/\\-/g, '-')}
                        </ReactMarkdown>

                      </div>

                      {msg.toolCalls?.length > 0 && (

                        <div className="tool-activity">

                          <span>Tools used:</span>

                          {msg.toolCalls.map((tool, i) => (
                            <span
                              className="tool-tag"
                              key={`${tool}-${i}`}
                            >
                              {tool}
                            </span>
                          ))}

                        </div>

                      )}

                    </div>

                  </div>

                ))}

                {loading && (

                  <div className="message-row assistant">

                    <div className="message-avatar">
                      <Sparkles size={17} />
                    </div>

                    <div className="message-bubble thinking">

                      <LoaderCircle
                        size={17}
                        className="spin"
                      />

                      Twiggy Genie is thinking...

                    </div>

                  </div>

                )}

              </div>

            )}

          </div>

          {/* CHAT INPUT */}

          <div className="chat-input-area">

            {error && (
              <div className="error-message">
                {error}
              </div>
            )}

            <div className="chat-input">

              <input
                value={message}
                onChange={e => setMessage(e.target.value)}
                placeholder="Ask me anything about food..."
                onKeyDown={e => {
                  if (e.key === 'Enter') {
                    sendMessage();
                  }
                }}
              />

              <button
                className="send-button"
                aria-label="Send message"
                disabled={loading || !message.trim()}
                onClick={() => sendMessage()}
              >
                <Send size={19} />
              </button>

            </div>

            <p>
              Powered by Gemini AI · Twiggy Genie
            </p>

          </div>

        </section>

        {/* CART PANEL */}

        <aside className="cart-panel">

          <div className="cart-heading">

            <div>
              <span className="eyebrow">
                YOUR SELECTION
              </span>

              <h2>My Cart</h2>
            </div>

            <div className="cart-icon">
              <ShoppingBag size={22} />
            </div>

          </div>

          {/* CART ITEMS */}

          <div className="cart-items">

            {cartLoading ? (

              <p className="cart-status">
                Loading your cart...
              </p>

            ) : cart.items.length === 0 ? (

              <div className="empty-cart">

                <div className="empty-cart-icon">
                  <ShoppingBag size={33} />
                </div>

                <h3>Your cart is empty</h3>

                <p>
                  Discover delicious food and add your favourites here.
                </p>

              </div>

            ) : (

              <div className="cart-item-list">

                {cart.items.map(item => (

                  <div
                    className="cart-item"
                    key={item.cart_item_id}
                  >

                    <div className="cart-item-info">

                      <h4>{item.dish_name}</h4>

                      <span>{item.restaurant_name}</span>

                      <p>
                        ₹{item.unit_price} × {item.quantity}
                      </p>

                    </div>

                    <strong>
                      ₹{item.subtotal}
                    </strong>

                  </div>

                ))}

              </div>

            )}

          </div>

          {/* CART FOOTER */}

          <div className="cart-footer">

            <div className="total-row">

              <span>
                Items ({cart.item_count})
              </span>

              <strong>
                ₹{cart.total}
              </strong>

            </div>

            <button
              className="checkout-button"
              disabled={
                cart.items.length === 0 ||
                cartLoading ||
                loading
              }
              onClick={() =>
                sendMessage('Preview my current order.')
              }
            >
              Preview Order
            </button>

            <span className="secure-note">
              Your order requires confirmation before placement.
            </span>

          </div>

          {/* ORDER TRACKING PANEL */}

          <section className="tracking-panel">

            <div className="tracking-heading">

              <div>
                <span className="eyebrow">
                  DELIVERY UPDATES
                </span>

                <h2>Track Your Order</h2>
              </div>

              <div className="cart-icon">
                <Package size={22} />
              </div>

            </div>

            <div className="tracking-search">

              <input
                type="number"
                min="1"
                placeholder="Enter Order ID"
                value={orderId}
                onChange={e => setOrderId(e.target.value)}
              />

              <button
                onClick={fetchOrder}
                disabled={orderLoading || !token.trim()}
                title="Refresh order status"
              >
                <RefreshCw
                  size={17}
                  className={orderLoading ? 'spin' : ''}
                />
              </button>

            </div>

            {orderLoading ? (

              <p className="tracking-message">
                Loading order details...
              </p>

            ) : orderError ? (

              <p className="tracking-error">
                {orderError}
              </p>

            ) : order ? (

              <div className="tracking-details">

                <div className="tracking-order-info">

                  <div>
                    <span>Order ID</span>
                    <strong>#{order.order_id}</strong>
                  </div>

                  <span className="order-status-badge">
                    {order.status.replaceAll('_', ' ')}
                  </span>

                </div>

                <div className="tracking-meta">

                  <p>
                    <Utensils size={15} />

                    {order.items?.map(item =>
                      `${item.name} × ${item.quantity}`
                    ).join(', ')}
                  </p>

                  <p>
                    <MapPin size={15} />
                    {order.delivery_address}
                  </p>

                  <p>
                    <ShoppingBag size={15} />
                    Total: ₹{order.total}
                  </p>

                </div>

                {order.status !== 'CANCELLED' && (

                  <div className="tracking-progress">

                    {[
                      'PLACED',
                      'ACCEPTED',
                      'PREPARING',
                      'OUT_FOR_DELIVERY',
                      'DELIVERED'
                    ].map((status, index) => {

                      const stages = [
                        'PLACED',
                        'ACCEPTED',
                        'PREPARING',
                        'OUT_FOR_DELIVERY',
                        'DELIVERED'
                      ];

                      const currentIndex =
                        stages.indexOf(order.status);

                      const completed = currentIndex >= index;

                      return (
                        <div
                          className={`tracking-stage ${
                            completed ? 'completed' : ''
                          }`}
                          key={status}
                        >

                          <div className="stage-icon">

                            {completed
                              ? <CheckCircle2 size={18} />
                              : <Clock size={18} />}

                          </div>

                          <span>
                            {status.replaceAll('_', ' ')}
                          </span>

                        </div>
                      );
                    })}

                  </div>

                )}

                {order.status === 'DELIVERED' ? (

                  <div className="tracking-note delivered-note">
                    <CheckCircle2 size={18} />

                    <span>
                      Your order has been delivered successfully. Enjoy your meal!
                    </span>
                  </div>

                ) : order.status === 'CANCELLED' ? (

                  <div className="tracking-note cancelled-note">
                    <span>
                      This order has been cancelled.
                    </span>
                  </div>

                ) : (

                  <div className="tracking-note">
                    <Truck size={16} />

                    <span>
                      Your order is being processed. We'll keep you updated!
                    </span>
                  </div>

                )}

              </div>

            ) : (

              <p className="tracking-message">
                Enter an order ID to see delivery updates.
              </p>

            )}

          </section>

        </aside>

      </main>

    </div>
  );
}

export default App;
