import React, { useState, useEffect } from 'react';
import { api } from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { LayoutDashboard, Utensils, Users, MessageSquareCode, Brain, PlusCircle, AlertTriangle, Sparkles, RefreshCw } from 'lucide-react';
import { ResponsiveContainer, Tooltip, PieChart, Pie, Cell } from 'recharts';

interface ChurnRisk {
  customer_name: string;
  customer_email: string;
  skip_rate: number;
  risk_score: string;
  reasons: string[];
}

interface FeedbackDashboard {
  averages: { taste: number; quantity: number; quality: number; packaging: number; delivery: number; overall: number };
  sentiments: { positive: number; neutral: number; negative: number };
  recent_reviews: any[];
}

interface TomorrowPrediction {
  date: string;
  lunch: { prediction: number; scheduled_skips: number; scheduled_extras: number };
  dinner: { prediction: number; scheduled_skips: number; scheduled_extras: number };
}

interface GroceryEstimate {
  date: string;
  lunch_menu: string[];
  lunch_count: number;
  dinner_menu: string[];
  dinner_count: number;
  ingredients: { ingredient: string; quantity: string }[];
}

interface BusinessInsights {
  churn_risks: ChurnRisk[];
  menu_performance: { top_dishes: any[]; low_dishes: any[]; common_complaints: any[] };
  business_metrics: { retention_rate: number; high_value_customers: any[]; peak_demand_days: any[] };
  wastage_recommendations: string[];
}

export const OwnerDashboard: React.FC = () => {
  const { user } = useAuth();
  const [messId, setMessId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  // Tab State
  const [activeTab, setActiveTab] = useState<'overview' | 'menu' | 'customers' | 'feedback' | 'ai'>('overview');

  // Backend States
  const [todayCounts, setTodayCounts] = useState<any>(null);
  const [customersList, setCustomersList] = useState<any[]>([]);
  const [feedbackData, setFeedbackData] = useState<FeedbackDashboard | null>(null);
  
  // AI States
  const [demandPredict, setDemandPredict] = useState<TomorrowPrediction | null>(null);
  const [groceryPredict, setGroceryPredict] = useState<GroceryEstimate | null>(null);
  const [insights, setInsights] = useState<BusinessInsights | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  // Menu Creator State
  const [menuDate, setMenuDate] = useState(new Date().toISOString().split('T')[0]);
  const [menuMeal, setMenuMeal] = useState('lunch');
  const [menuItemsText, setMenuItemsText] = useState('["Paneer Butter Masala", "Dal Fry", "Tawa Roti", "Plain Rice", "Salad"]');
  const [menuIsSpecial, setMenuIsSpecial] = useState(false);
  const [menuLoading, setMenuLoading] = useState(false);

  // Delivery Staff Assignments
  const [deliveries, setDeliveries] = useState<any[]>([]);
  const [staffList, setStaffList] = useState<any[]>([]);
  const [deliveryLoading, setDeliveryLoading] = useState(false);

  useEffect(() => {
    fetchOwnerMess();
  }, []);

  const fetchOwnerMess = async () => {
    setLoading(true);
    try {
      // Find all messes and find ours
      const list = await api.get("/api/marketplace/messes");
      const ours = list.find((m: any) => m.owner_id === user?.id);
      if (ours) {
        setMessId(ours.id);
        await loadDashboardData(ours.id);
      } else {
        alert("Mess profile not found! Please register a mess profile first.");
      }
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  const loadDashboardData = async (_mId: number) => {
    try {
      const counts = await api.get("/api/meals/today-counts");
      setTodayCounts(counts);

      const custs = await api.get("/api/subscriptions/owner-subscriptions");
      setCustomersList(custs);

      const fbs = await api.get("/api/feedback/dashboard");
      setFeedbackData(fbs);

      const delivs = await api.get("/api/deliveries");
      setDeliveries(delivs);

      const staffs = await api.get("/api/deliveries/staff-members");
      setStaffList(staffs);
    } catch (err) {
      console.error("Error loading dashboard metrics", err);
    }
  };

  const loadAIData = async () => {
    if (!messId) return;
    setAiLoading(true);
    try {
      const demand = await api.get(`/api/ai/predict-demand/${messId}`);
      setDemandPredict(demand);

      const groceries = await api.get(`/api/ai/predict-ingredients/${messId}`);
      setGroceryPredict(groceries);

      const ins = await api.get(`/api/ai/business-insights/${messId}`);
      setInsights(ins);
    } catch (err) {
      console.error("AI Predictions load failed", err);
    } finally {
      setAiLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'ai' && !insights) {
      loadAIData();
    }
  }, [activeTab]);

  const handleMenuSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMenuLoading(true);
    try {
      // Format verify
      JSON.parse(menuItemsText);
      
      const payload = {
        date: menuDate,
        meal_type: menuMeal,
        items: menuItemsText,
        is_special: menuIsSpecial
      };

      await api.post("/api/menu", payload);
      alert(`Menu for ${menuMeal} on ${menuDate} set successfully!`);
    } catch (err: any) {
      alert("Invalid JSON format. Must be like: [\"Item 1\", \"Item 2\"]");
    } finally {
      setMenuLoading(false);
    }
  };

  const handleAssignStaff = async (deliveryId: number, staffId: number | null) => {
    setDeliveryLoading(true);
    try {
      await api.post("/api/deliveries/assign", { delivery_id: deliveryId, staff_id: staffId || null });
      alert("Delivery staff assigned successfully!");
      // Reload deliveries
      const delivs = await api.get("/api/deliveries");
      setDeliveries(delivs);
    } catch (err: any) {
      alert(err.message || "Assignment failed.");
    } finally {
      setDeliveryLoading(false);
    }
  };

  // Recharts configurations
  const sentimentData = feedbackData ? [
    { name: 'Positive', value: feedbackData.sentiments.positive, color: '#10b981' },
    { name: 'Neutral', value: feedbackData.sentiments.neutral, color: '#6b7280' },
    { name: 'Negative', value: feedbackData.sentiments.negative, color: '#f43f5e' }
  ] : [];

  return (
    <div className="min-h-screen pt-20 px-6 max-w-7xl mx-auto space-y-8">
      {/* Upper Stats Banner */}
      <div className="glass p-8 rounded-3xl border border-white/5 glow-indigo flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
        <div>
          <span className="text-xs uppercase bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 font-semibold px-2.5 py-1 rounded-full">Mess Admin panel</span>
          <h1 className="text-3xl font-extrabold text-white mt-3">Rahul's Mess Hub</h1>
          <p className="text-gray-400 text-sm mt-1">Manage kitchen recipes, deliveries, subscription payments, and view AI forecast statistics.</p>
        </div>
        
        <button 
          onClick={() => loadDashboardData(messId || 0)}
          className="flex items-center space-x-1.5 px-4 py-2.5 text-xs font-semibold bg-slate-900 hover:bg-slate-800 border border-white/10 rounded-xl text-gray-400 hover:text-white transition-all cursor-pointer"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Reload Hub</span>
        </button>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-white/5 gap-6 overflow-x-auto">
        <button 
          onClick={() => setActiveTab('overview')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer flex items-center space-x-1.5 shrink-0 ${activeTab === 'overview' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          <LayoutDashboard className="h-4 w-4" />
          <span>Daily Operations</span>
        </button>
        <button 
          onClick={() => setActiveTab('menu')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer flex items-center space-x-1.5 shrink-0 ${activeTab === 'menu' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          <Utensils className="h-4 w-4" />
          <span>Menu Planner</span>
        </button>
        <button 
          onClick={() => setActiveTab('customers')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer flex items-center space-x-1.5 shrink-0 ${activeTab === 'customers' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          <Users className="h-4 w-4" />
          <span>Subscribers & Dues</span>
        </button>
        <button 
          onClick={() => setActiveTab('feedback')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer flex items-center space-x-1.5 shrink-0 ${activeTab === 'feedback' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          <MessageSquareCode className="h-4 w-4" />
          <span>Reviews Sentiment</span>
        </button>
        <button 
          onClick={() => setActiveTab('ai')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer flex items-center space-x-1.5 shrink-0 ${activeTab === 'ai' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          <Brain className="h-4 w-4" />
          <span>AI Demand & Ingredients</span>
        </button>
      </div>

      {loading ? (
        <div className="text-center py-20 text-gray-400">Initialising control systems...</div>
      ) : (
        <div className="space-y-8">
          {/* TAB 1: DAILY OPERATIONS OVERVIEW */}
          {activeTab === 'overview' && todayCounts && (
            <div className="space-y-8">
              {/* Main Counts */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {[
                  { title: "Lunch Prep Count", count: todayCounts.counts.lunch.final_count, desc: `Base: ${todayCounts.counts.lunch.consumed} | Extra: ${todayCounts.counts.lunch.extra}`, color: "text-indigo-400" },
                  { title: "Dinner Prep Count", count: todayCounts.counts.dinner.final_count, desc: `Base: ${todayCounts.counts.dinner.consumed} | Extra: ${todayCounts.counts.dinner.extra}`, color: "text-indigo-400" },
                  { title: "Today's Skip Requests", count: todayCounts.counts.lunch.skipped + todayCounts.counts.dinner.skipped, desc: "Total canceled headcounts", color: "text-rose-400" },
                  { title: "Active Customers", count: todayCounts.active_subscribers, desc: "Subscribers active today", color: "text-emerald-400" }
                ].map((stat, i) => (
                  <div key={i} className="glass p-6 rounded-2xl border border-white/5 flex flex-col justify-between">
                    <span className="text-xs text-gray-500 font-semibold uppercase">{stat.title}</span>
                    <span className={`text-4xl font-black ${stat.color} my-3`}>{stat.count}</span>
                    <span className="text-xs text-gray-400">{stat.desc}</span>
                  </div>
                ))}
              </div>

              {/* Delivery Assignment Board */}
              <div className="glass p-6 rounded-2xl border border-white/5 space-y-4">
                <h3 className="font-bold text-lg text-white">Daily Delivery Assignments</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm border-collapse">
                    <thead>
                      <tr className="border-b border-white/5 text-gray-500 text-xs">
                        <th className="pb-3 font-semibold uppercase">Customer</th>
                        <th className="pb-3 font-semibold uppercase">Meal</th>
                        <th className="pb-3 font-semibold uppercase">Drop status</th>
                        <th className="pb-3 font-semibold uppercase">Tiffins</th>
                        <th className="pb-3 font-semibold uppercase">Assigned Staff</th>
                        <th className="pb-3 font-semibold uppercase text-right">Assign Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {deliveries.map((del) => (
                        <tr key={del.id} className="hover:bg-white/[0.01] transition-all">
                          <td className="py-3.5">
                            <div className="font-semibold text-white">{del.customer_name}</div>
                            <div className="text-xs text-gray-500">{del.customer_phone}</div>
                          </td>
                          <td className="py-3.5 capitalize text-gray-400">{del.meal_type}</td>
                          <td className="py-3.5">
                            <span className={`px-2 py-0.5 text-xs rounded-full border ${
                              del.status === 'delivered' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300' :
                              del.status === 'assigned' || del.status === 'in_transit' ? 'bg-indigo-500/10 border-indigo-500/20 text-indigo-300' :
                              'bg-rose-500/10 border-rose-500/20 text-rose-300'
                            }`}>
                              {del.status}
                            </span>
                          </td>
                          <td className="py-3.5">
                            <span className={`text-xs ${del.collected_tiffins ? 'text-emerald-400 font-semibold' : 'text-gray-600'}`}>
                              {del.collected_tiffins ? "Collected" : "Pending Collection"}
                            </span>
                          </td>
                          <td className="py-3.5 text-gray-300 text-xs">{del.staff_name}</td>
                          <td className="py-3.5 text-right">
                            <select
                              value={del.staff_id || ""}
                              onChange={(e) => handleAssignStaff(del.id, e.target.value ? parseInt(e.target.value) : null)}
                              className="px-2 py-1 bg-slate-900 border border-white/10 rounded-lg text-xs text-indigo-400 focus:outline-none"
                              disabled={deliveryLoading}
                            >
                              <option value="">Owner (Self)</option>
                              {staffList.map((st) => (
                                <option key={st.id} value={st.id}>{st.name}</option>
                              ))}
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: MENU PLANNER */}
          {activeTab === 'menu' && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
              {/* Menu Editor Form */}
              <div className="lg:col-span-5 glass p-6 rounded-2xl border border-white/5 space-y-6">
                <div>
                  <h3 className="font-bold text-lg text-white flex items-center space-x-2">
                    <PlusCircle className="h-5 w-5 text-indigo-400" />
                    <span>Post Daily Menu</span>
                  </h3>
                  <p className="text-xs text-gray-500 mt-1">Configure food items to display on customer calendars and train ingredients AI.</p>
                </div>

                <form onSubmit={handleMenuSubmit} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Target Date</label>
                    <input 
                      type="date"
                      value={menuDate}
                      onChange={(e) => setMenuDate(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Meal Type</label>
                    <select 
                      value={menuMeal}
                      onChange={(e) => setMenuMeal(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm focus:outline-none focus:border-indigo-500"
                    >
                      <option value="lunch">Lunch Menu</option>
                      <option value="dinner">Dinner Menu</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1.5">Menu Items (JSON Format)</label>
                    <textarea 
                      value={menuItemsText}
                      onChange={(e) => setMenuItemsText(e.target.value)}
                      rows={4}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm font-mono focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                  <div className="flex items-center space-x-2.5 pt-2">
                    <input 
                      type="checkbox"
                      id="special"
                      checked={menuIsSpecial}
                      onChange={(e) => setMenuIsSpecial(e.target.checked)}
                      className="rounded bg-slate-900 border-white/10 text-indigo-600 focus:ring-0"
                    />
                    <label htmlFor="special" className="text-xs text-gray-300 font-semibold cursor-pointer">Mark as Special Sunday/Festival Meal</label>
                  </div>
                  <button 
                    type="submit"
                    disabled={menuLoading}
                    className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 text-white font-bold rounded-xl shadow-lg transition-all text-sm cursor-pointer"
                  >
                    {menuLoading ? "Saving menu..." : "Publish Menu"}
                  </button>
                </form>
              </div>

              {/* Tips & Recipes */}
              <div className="lg:col-span-7 glass p-6 rounded-2xl border border-white/5 space-y-6">
                <h3 className="font-bold text-lg text-white">Menu Reference Recipe Keys</h3>
                <p className="text-xs text-gray-400">Our Ingredient Prediction model detects these exact keywords in your menus to automatically calculate raw weights. Include them in your JSON lists:</p>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                  {[
                    { key: "Paneer", items: "Paneer Butter Masala, Kadhai Paneer" },
                    { key: "Chicken", items: "Chicken Curry, Butter Chicken" },
                    { key: "Rice", items: "Jeera Rice, Plain Rice" },
                    { key: "Roti", items: "Tawa Roti, Chapati" },
                    { key: "Dal", items: "Dal Fry, Dal Tadka" },
                    { key: "Aloo", items: "Aloo Gobhi, Dum Aloo" }
                  ].map((rec, i) => (
                    <div key={i} className="bg-slate-950/60 p-4 rounded-xl border border-white/5">
                      <div className="font-bold text-indigo-400 text-sm">{rec.key}</div>
                      <div className="text-[10px] text-gray-500 mt-1">{rec.items}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: CUSTOMERS & PAYMENTS */}
          {activeTab === 'customers' && (
            <div className="glass p-6 rounded-2xl border border-white/5 space-y-4">
              <h3 className="font-bold text-lg text-white">Active Subscriber Profiles</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-white/5 text-gray-500 text-xs">
                      <th className="pb-3 font-semibold uppercase">Subscriber</th>
                      <th className="pb-3 font-semibold uppercase">Plan Type</th>
                      <th className="pb-3 font-semibold uppercase">Duration</th>
                      <th className="pb-3 font-semibold uppercase">Meals Left</th>
                      <th className="pb-3 font-semibold uppercase text-right">Dues / Pending Balance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {customersList.map((cust) => (
                      <tr key={cust.id} className="hover:bg-white/[0.01] transition-all">
                        <td className="py-3.5">
                          <div className="font-semibold text-white">{cust.customer_name}</div>
                          <div className="text-xs text-gray-500">{cust.customer_email} | {cust.customer_phone}</div>
                        </td>
                        <td className="py-3.5">
                          <div className="font-medium text-white">{cust.plan_name}</div>
                          <div className="text-xs text-indigo-400 capitalize">{cust.meal_type}</div>
                        </td>
                        <td className="py-3.5 text-xs text-gray-400">
                          {cust.start_date} to {cust.end_date}
                        </td>
                        <td className="py-3.5 text-white font-bold">{cust.remaining_meals}</td>
                        <td className="py-3.5 text-right font-black text-rose-400">₹{cust.dues}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 4: REVIEW SENTIMENTS */}
          {activeTab === 'feedback' && feedbackData && (
            <div className="space-y-8">
              {/* Ratings Summary */}
              <div className="grid grid-cols-1 md:grid-cols-6 gap-6">
                {[
                  { name: "Taste", val: feedbackData.averages.taste },
                  { name: "Quantity", val: feedbackData.averages.quantity },
                  { name: "Quality", val: feedbackData.averages.quality },
                  { name: "Packaging", val: feedbackData.averages.packaging },
                  { name: "Delivery", val: feedbackData.averages.delivery },
                  { name: "Overall Rating", val: feedbackData.averages.overall, main: true }
                ].map((item, i) => (
                  <div key={i} className={`glass p-6 rounded-2xl border flex flex-col items-center justify-between text-center ${item.main ? 'border-indigo-500 bg-indigo-500/10 md:col-span-1 shadow-lg' : 'border-white/5 md:col-span-1'}`}>
                    <span className="text-xs text-gray-400 font-semibold">{item.name}</span>
                    <span className={`text-2xl font-black mt-2 ${item.main ? 'text-indigo-400' : 'text-amber-400'}`}>{item.val}</span>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                {/* Sentiment Pie */}
                <div className="lg:col-span-4 glass p-6 rounded-2xl border border-white/5 flex flex-col justify-between">
                  <div>
                    <h3 className="font-bold text-lg text-white mb-1">Sentiment Category</h3>
                    <p className="text-xs text-gray-500">Classified using NLP Lexicon</p>
                  </div>
                  {sentimentData.some(d => d.value > 0) ? (
                    <div className="h-64 flex justify-center items-center relative">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={sentimentData}
                            innerRadius={60}
                            outerRadius={80}
                            paddingAngle={5}
                            dataKey="value"
                          >
                            {sentimentData.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.color} />
                            ))}
                          </Pie>
                          <Tooltip />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <div className="py-20 text-center text-xs text-gray-500">No review texts logged.</div>
                  )}
                  <div className="flex justify-around text-xs mt-2 border-t border-white/5 pt-4">
                    {sentimentData.map((d, i) => (
                      <div key={i} className="flex items-center space-x-1.5">
                        <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                        <span className="text-gray-400 font-medium">{d.name}: {d.value}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Feedback Comment List */}
                <div className="lg:col-span-8 glass p-6 rounded-2xl border border-white/5 space-y-4">
                  <h3 className="font-bold text-lg text-white">Recent Customer Comments</h3>
                  <div className="space-y-4 max-h-[350px] overflow-y-auto pr-2">
                    {feedbackData.recent_reviews.map((rev) => (
                      <div key={rev.id} className="bg-slate-950/40 p-4 rounded-xl border border-white/5 space-y-2">
                        <div className="flex justify-between items-start">
                          <div>
                            <span className="font-semibold text-white text-sm">{rev.customer_name}</span>
                            <span className="text-[10px] text-gray-500 ml-2">{rev.date} ({rev.meal_type})</span>
                          </div>
                          <span className={`text-[10px] px-2 py-0.5 border rounded-full capitalize font-semibold ${
                            rev.sentiment === 'positive' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' :
                            rev.sentiment === 'negative' ? 'bg-rose-500/10 border-rose-500/20 text-rose-400' :
                            'bg-slate-800 border-white/5 text-gray-400'
                          }`}>
                            {rev.sentiment}
                          </span>
                        </div>
                        <p className="text-xs text-gray-300">{rev.comment}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 5: AI PREDICTIONS & INSIGHTS */}
          {activeTab === 'ai' && (
            <div className="space-y-8">
              {aiLoading ? (
                <div className="text-center py-20 text-gray-400 flex flex-col justify-center items-center space-y-3">
                  <RefreshCw className="h-8 w-8 text-indigo-400 animate-spin" />
                  <span>AI Engine is processing logs, evaluating user retention, and computing recipes...</span>
                </div>
              ) : (
                <div className="space-y-8">
                  {/* Tomorrow's forecast cards */}
                  {demandPredict && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                      {/* Lunch Forecast */}
                      <div className="glass p-6 rounded-2xl border border-indigo-500/20 relative overflow-hidden">
                        <div className="absolute top-0 right-0 p-3 bg-indigo-500/10 text-indigo-400 rounded-bl-2xl">
                          <Sparkles className="h-5 w-5 animate-pulse" />
                        </div>
                        <h3 className="font-bold text-lg text-white mb-4">AI Lunch Demand Prediction</h3>
                        <div className="flex items-baseline space-x-2">
                          <span className="text-5xl font-black text-white">{demandPredict.lunch.prediction}</span>
                          <span className="text-sm text-gray-400">meals forecasted</span>
                        </div>
                        <div className="grid grid-cols-2 gap-4 mt-6 border-t border-white/5 pt-4 text-xs text-gray-400">
                          <div>Scheduled Skips: <span className="font-semibold text-rose-400">{demandPredict.lunch.scheduled_skips}</span></div>
                          <div>Scheduled Extras: <span className="font-semibold text-emerald-400">{demandPredict.lunch.scheduled_extras}</span></div>
                        </div>
                      </div>

                      {/* Dinner Forecast */}
                      <div className="glass p-6 rounded-2xl border border-indigo-500/20 relative overflow-hidden">
                        <div className="absolute top-0 right-0 p-3 bg-indigo-500/10 text-indigo-400 rounded-bl-2xl">
                          <Sparkles className="h-5 w-5 animate-pulse" />
                        </div>
                        <h3 className="font-bold text-lg text-white mb-4">AI Dinner Demand Prediction</h3>
                        <div className="flex items-baseline space-x-2">
                          <span className="text-5xl font-black text-white">{demandPredict.dinner.prediction}</span>
                          <span className="text-sm text-gray-400">meals forecasted</span>
                        </div>
                        <div className="grid grid-cols-2 gap-4 mt-6 border-t border-white/5 pt-4 text-xs text-gray-400">
                          <div>Scheduled Skips: <span className="font-semibold text-rose-400">{demandPredict.dinner.scheduled_skips}</span></div>
                          <div>Scheduled Extras: <span className="font-semibold text-emerald-400">{demandPredict.dinner.scheduled_extras}</span></div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Grocery List Ingredients & Churn Risk */}
                  <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                    {/* Ingredients Estimate */}
                    {groceryPredict && (
                      <div className="lg:col-span-7 glass p-6 rounded-2xl border border-white/5 space-y-4">
                        <div>
                          <h3 className="font-bold text-lg text-white">AI Scaled Grocery Requirements</h3>
                          <p className="text-xs text-gray-500">Autocomputed based on tomorrow's lunch and dinner menu items and predicted headcount.</p>
                        </div>
                        
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                          {groceryPredict.ingredients.map((ing, i) => (
                            <div key={i} className="flex justify-between items-center p-3 bg-slate-950/60 rounded-xl border border-white/5 text-sm">
                              <span className="text-gray-300 font-semibold">{ing.ingredient}</span>
                              <span className="text-indigo-400 font-bold">{ing.quantity}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Churn Risks & Insights */}
                    {insights && (
                      <div className="lg:col-span-5 space-y-6">
                        {/* Churn Risks Card */}
                        <div className="glass p-6 rounded-2xl border border-rose-500/10 space-y-4">
                          <div className="flex items-center space-x-2 text-rose-400">
                            <AlertTriangle className="h-5 w-5" />
                            <h3 className="font-bold text-lg text-white">Subscribers at Churn Risk</h3>
                          </div>
                          
                          {insights.churn_risks.length === 0 ? (
                            <p className="text-gray-500 text-xs py-4">All subscribers show consistent logs and positive sentiments.</p>
                          ) : (
                            <div className="space-y-4">
                              {insights.churn_risks.map((c, i) => (
                                <div key={i} className="bg-slate-950/60 p-4 rounded-xl border border-rose-500/10 space-y-2">
                                  <div className="flex justify-between items-start">
                                    <div>
                                      <div className="font-bold text-white text-sm">{c.customer_name}</div>
                                      <div className="text-[10px] text-gray-500">{c.customer_email}</div>
                                    </div>
                                    <span className="text-[10px] px-2 py-0.5 bg-rose-500/20 text-rose-300 border border-rose-500/30 rounded font-semibold uppercase">{c.risk_score} Risk</span>
                                  </div>
                                  <div className="text-xs text-rose-300 list-disc list-inside">
                                    {c.reasons.map((r, idx) => <div key={idx}>• {r}</div>)}
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>

                        {/* AI Wastage Recommendations */}
                        <div className="glass p-6 rounded-2xl border border-emerald-500/10 space-y-4">
                          <div className="flex items-center space-x-2 text-emerald-400">
                            <Sparkles className="h-5 w-5" />
                            <h3 className="font-bold text-lg text-white">AI Business & Wastage Tips</h3>
                          </div>
                          <div className="space-y-3 text-xs text-gray-300">
                            {insights.wastage_recommendations.map((tip, i) => (
                              <div key={i} className="flex items-start space-x-2">
                                <span className="text-emerald-400 font-bold shrink-0">✓</span>
                                <span>{tip}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
export default OwnerDashboard;
