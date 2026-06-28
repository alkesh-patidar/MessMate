import React, { useState, useEffect } from 'react';
import { api } from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { Search, Star, MapPin, Phone, ShieldCheck, CreditCard, ChevronRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface Plan {
  id: number;
  name: string;
  type: string;
  price: number;
  meal_type: string;
  description: string;
  max_meals: number;
}

interface Mess {
  id: number;
  name: string;
  description: string;
  address: string;
  latitude: number;
  longitude: number;
  image_url: string;
  rating: number;
  contact_number: string;
}

export const Home: React.FC = () => {
  const { token, user } = useAuth();
  const navigate = useNavigate();
  const [messes, setMesses] = useState<Mess[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedMess, setSelectedMess] = useState<Mess | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<Plan | null>(null);
  const [showCheckout, setShowCheckout] = useState(false);
  
  // Checkout form details
  const [paymentMethod, setPaymentMethod] = useState('upi');
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [checkoutSuccess, setCheckoutSuccess] = useState(false);

  useEffect(() => {
    fetchMesses();
  }, []);

  const fetchMesses = async (searchVal = '') => {
    setLoading(true);
    try {
      const data = await api.get(`/api/marketplace/messes${searchVal ? `?search=${searchVal}` : ''}`);
      setMesses(data);
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchMesses(search);
  };

  const handleSelectMess = async (mess: Mess) => {
    setSelectedMess(mess);
    setSelectedPlan(null);
    try {
      const data = await api.get(`/api/marketplace/messes/${mess.id}`);
      setPlans(data.plans || []);
    } catch (err) {
      console.error(err);
    }
  };

  const handleSubscribeClick = (plan: Plan) => {
    if (!token) {
      navigate('/login');
      return;
    }
    if (user?.role !== 'customer') {
      alert("Only customers can subscribe to mess plans.");
      return;
    }
    setSelectedPlan(plan);
    setShowCheckout(true);
  };

  const handleCheckoutSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPlan) return;
    
    setCheckoutLoading(true);
    try {
      const startDate = new Date();
      const endDate = new Date();
      if (selectedPlan.type === 'monthly') {
        endDate.setDate(startDate.getDate() + 30);
      } else if (selectedPlan.type === 'weekly') {
        endDate.setDate(startDate.getDate() + 7);
      } else {
        endDate.setDate(startDate.getDate() + 1); // Daily plan
      }
      
      const payload = {
        plan_id: selectedPlan.id,
        start_date: startDate.toISOString().split('T')[0],
        end_date: endDate.toISOString().split('T')[0],
        payment_method: paymentMethod
      };
      
      await api.post("/api/subscriptions/subscribe", payload);
      setCheckoutSuccess(true);
      setTimeout(() => {
        setShowCheckout(false);
        setCheckoutSuccess(false);
        navigate("/customer");
      }, 2000);
    } catch (err: any) {
      alert(err.message || "Failed to complete checkout.");
    } finally {
      setCheckoutLoading(false);
    }
  };

  return (
    <div className="min-h-screen pt-20 px-6 max-w-7xl mx-auto">
      <div className="text-center my-10 relative">
        <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white mb-4">
          Discover Local <span className="text-indigo-400">Smart Mess & Tiffin</span> Services
        </h1>
        <p className="text-gray-400 max-w-2xl mx-auto text-lg">
          Browse menus, check review analytics, subscribe to daily meal plans, and manage skips with AI demand forecasts.
        </p>

        {/* Search Bar */}
        <form onSubmit={handleSearchSubmit} className="mt-8 max-w-2xl mx-auto flex items-center bg-slate-900/60 border border-white/10 rounded-2xl p-2 focus-within:border-indigo-500/50 shadow-xl">
          <div className="pl-3 text-gray-500">
            <Search className="h-6 w-6" />
          </div>
          <input
            type="text"
            placeholder="Search by mess name, address, food style..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-transparent border-0 pl-3 pr-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-0 text-sm"
          />
          <button type="submit" className="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white font-bold rounded-xl shadow-lg transition-all cursor-pointer">
            Search
          </button>
        </form>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 my-10">
        {/* Mess List (Left) */}
        <div className={`lg:col-span-${selectedMess ? '5' : '12'} space-y-6`}>
          <h2 className="text-xl font-bold text-white flex items-center space-x-2">
            <span>Nearby Kitchens</span>
            <span className="px-2 py-0.5 text-xs bg-indigo-500/20 text-indigo-300 rounded-full font-medium">{messes.length} Found</span>
          </h2>
          
          {loading ? (
            <div className="text-center py-20 text-gray-400">Loading kitchens...</div>
          ) : messes.length === 0 ? (
            <div className="text-center py-20 text-gray-400">No messes found matching your search.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-1 gap-6">
              {messes.map((mess) => (
                <div 
                  key={mess.id}
                  onClick={() => handleSelectMess(mess)}
                  className={`glass p-6 rounded-2xl cursor-pointer transition-all border ${selectedMess?.id === mess.id ? 'border-indigo-500 ring-1 ring-indigo-500/50 bg-slate-900/60' : 'border-white/5 hover:border-indigo-500/30'}`}
                >
                  <div className="flex space-x-4">
                    <img 
                      src={mess.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400"} 
                      alt={mess.name}
                      className="w-20 h-20 rounded-xl object-cover border border-white/10 shrink-0"
                    />
                    <div className="space-y-1">
                      <div className="flex items-center space-x-2">
                        <h3 className="font-bold text-lg text-white hover:text-indigo-400 transition-colors">{mess.name}</h3>
                        <span className="flex items-center space-x-1 text-amber-400 text-sm font-semibold">
                          <Star className="h-4 w-4 fill-amber-400" />
                          <span>{mess.rating}</span>
                        </span>
                      </div>
                      <p className="text-sm text-gray-400 line-clamp-2">{mess.description}</p>
                      
                      <div className="flex items-center text-xs text-gray-500 space-x-3 pt-2">
                        <span className="flex items-center space-x-1">
                          <MapPin className="h-3.5 w-3.5" />
                          <span className="truncate max-w-[150px]">{mess.address.split(',')[0]}</span>
                        </span>
                        {mess.contact_number && (
                          <span className="flex items-center space-x-1">
                            <Phone className="h-3.5 w-3.5" />
                            <span>{mess.contact_number}</span>
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Mess Detail View (Right) */}
        {selectedMess && (
          <div className="lg:col-span-7 space-y-6">
            <div className="glass p-8 rounded-3xl border border-white/5 glow-indigo space-y-6">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/5 pb-6">
                <div>
                  <h2 className="text-2xl font-extrabold text-white">{selectedMess.name}</h2>
                  <p className="text-gray-400 text-sm mt-1">{selectedMess.description}</p>
                  <p className="text-indigo-400 text-xs mt-2 flex items-center space-x-1">
                    <MapPin className="h-4 w-4" />
                    <span>{selectedMess.address}</span>
                  </p>
                </div>
                <img 
                  src={selectedMess.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=500"} 
                  alt={selectedMess.name} 
                  className="w-full md:w-36 h-24 rounded-2xl object-cover border border-white/10"
                />
              </div>

              {/* Map simulation */}
              <div className="bg-slate-950/80 rounded-2xl border border-white/5 p-4 flex flex-col justify-center items-center relative overflow-hidden h-40">
                <div className="absolute inset-0 opacity-10 bg-[radial-gradient(#6366f1_1px,transparent_1px)] [background-size:16px_16px]" />
                <MapPin className="h-8 w-8 text-indigo-400 mb-2 relative animate-bounce" />
                <span className="font-semibold text-white relative text-sm">Interactive Mess Location</span>
                <span className="text-xs text-gray-500 mt-1 relative">Coordinates: {selectedMess.latitude || 28.6273}, {selectedMess.longitude || 77.3725}</span>
                <span className="absolute bottom-2 right-3 text-[10px] px-2 py-0.5 bg-slate-900 border border-white/5 rounded-full text-indigo-400 font-mono">Radar Mocked</span>
              </div>

              {/* Subscription Plans */}
              <div className="space-y-4">
                <h3 className="font-bold text-lg text-white">Choose Tiffin Plan</h3>
                {plans.length === 0 ? (
                  <p className="text-gray-500 text-sm">No subscription plans available for this mess.</p>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {plans.map((plan) => (
                      <div key={plan.id} className="bg-slate-950/40 hover:bg-slate-950/70 border border-white/5 hover:border-indigo-500/40 p-5 rounded-2xl flex flex-col justify-between transition-all h-full">
                        <div>
                          <div className="flex justify-between items-start mb-2">
                            <h4 className="font-bold text-white text-base">{plan.name}</h4>
                            <span className="text-xs px-2 py-0.5 bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 rounded font-medium uppercase">{plan.type}</span>
                          </div>
                          <p className="text-xs text-gray-400 line-clamp-3 mb-4">{plan.description}</p>
                          <div className="text-xs text-indigo-300 mb-2">
                            Type: <span className="font-semibold uppercase">{plan.meal_type}</span> ({plan.max_meals} meals max)
                          </div>
                        </div>

                        <div className="flex items-center justify-between border-t border-white/5 pt-4 mt-2">
                          <span className="text-xl font-extrabold text-white">₹{plan.price}</span>
                          <button 
                            onClick={() => handleSubscribeClick(plan)}
                            className="px-4 py-2 text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg shadow transition-all cursor-pointer flex items-center space-x-1"
                          >
                            <span>Subscribe</span>
                            <ChevronRight className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Checkout Modal */}
      {showCheckout && selectedPlan && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass max-w-md w-full p-8 rounded-3xl border border-white/10 relative glow-indigo animate-in fade-in zoom-in-95 duration-150">
            {checkoutSuccess ? (
              <div className="text-center py-8">
                <div className="inline-flex p-4 rounded-full bg-emerald-500/20 text-emerald-400 mb-4 border border-emerald-500/30">
                  <ShieldCheck className="h-12 w-12" />
                </div>
                <h3 className="text-2xl font-bold text-white mb-2">Payment Successful!</h3>
                <p className="text-gray-400 text-sm">Your subscription is active. Preparing your first tiffin logs.</p>
              </div>
            ) : (
              <form onSubmit={handleCheckoutSubmit} className="space-y-6">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-xl font-bold text-white">Secure Checkout</h3>
                    <p className="text-xs text-gray-500 mt-1">Simulating Razorpay Payment Gateway</p>
                  </div>
                  <button 
                    type="button" 
                    onClick={() => setShowCheckout(false)}
                    className="p-1 rounded bg-white/5 text-gray-400 hover:text-white"
                  >
                    ✕
                  </button>
                </div>

                <div className="bg-slate-950/60 rounded-2xl border border-white/5 p-4 space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">Subscription Plan:</span>
                    <span className="font-semibold text-white">{selectedPlan.name}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">Price (INR):</span>
                    <span className="font-bold text-white">₹{selectedPlan.price}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">Duration:</span>
                    <span className="text-indigo-400 font-semibold uppercase">{selectedPlan.type}</span>
                  </div>
                </div>

                <div className="space-y-3">
                  <label className="block text-sm font-semibold text-gray-300">Payment Option</label>
                  <div className="grid grid-cols-2 gap-4">
                    <label className={`flex items-center justify-center p-3 rounded-xl border text-sm font-semibold cursor-pointer transition-all ${paymentMethod === 'upi' ? 'bg-indigo-600/10 border-indigo-500 text-indigo-400' : 'bg-slate-900 border-white/5 text-gray-400 hover:border-white/10'}`}>
                      <input type="radio" value="upi" checked={paymentMethod === 'upi'} onChange={() => setPaymentMethod('upi')} className="sr-only" />
                      <span>BHIM / UPI</span>
                    </label>
                    <label className={`flex items-center justify-center p-3 rounded-xl border text-sm font-semibold cursor-pointer transition-all ${paymentMethod === 'card' ? 'bg-indigo-600/10 border-indigo-500 text-indigo-400' : 'bg-slate-900 border-white/5 text-gray-400 hover:border-white/10'}`}>
                      <input type="radio" value="card" checked={paymentMethod === 'card'} onChange={() => setPaymentMethod('card')} className="sr-only" />
                      <span>Debit/Credit Card</span>
                    </label>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={checkoutLoading}
                  className="w-full flex items-center justify-center space-x-2 py-3 px-4 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 text-white font-bold rounded-xl shadow-lg hover:shadow-indigo-600/20 transition-all cursor-pointer"
                >
                  <CreditCard className="h-4 w-4" />
                  <span>{checkoutLoading ? 'Processing...' : `Pay ₹${selectedPlan.price}`}</span>
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
export default Home;
