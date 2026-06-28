import React, { useState, useEffect } from 'react';
import { api } from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { MessageSquareHeart, Star, ArrowUpRight, Ban } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, PieChart, Pie, Cell } from 'recharts';

interface Log {
  id: number;
  date: string;
  meal_type: string;
  status: string;
  feedback_id?: number;
}

interface Stats {
  total: number;
  consumed: number;
  skipped: number;
  extra: number;
  remaining: number;
  dues: number;
}

export const CustomerDashboard: React.FC = () => {
  const { user } = useAuth();
  const [logs, setLogs] = useState<Log[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  
  // Skip / Extra Forms State
  const [actionDate, setActionDate] = useState(new Date().toISOString().split('T')[0]);
  const [actionMeal, setActionMeal] = useState('lunch');
  const [actionLoading, setActionLoading] = useState(false);

  // Feedback State
  const [feedbackLog, setFeedbackLog] = useState<Log | null>(null);
  const [ratingTaste, setRatingTaste] = useState(5);
  const [ratingQty, setRatingQty] = useState(5);
  const [ratingQual, setRatingQual] = useState(5);
  const [ratingPack, setRatingPack] = useState(5);
  const [ratingDel, setRatingDel] = useState(5);
  const [comment, setComment] = useState('');
  const [feedbackLoading, setFeedbackLoading] = useState(false);

  const [activeTab, setActiveTab] = useState<'overview' | 'logs' | 'actions'>('overview');

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const data = await api.get("/api/meals/my-logs");
      setLogs(data.logs || []);
      setStats(data.stats || null);
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  const handleSkipSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      await api.post("/api/meals/skip", { date: actionDate, meal_type: actionMeal });
      alert(`Successfully registered Skip request for ${actionMeal} on ${actionDate}`);
      fetchLogs();
    } catch (err: any) {
      alert(err.message || "Failed to schedule skip.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleExtraSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await api.post("/api/meals/extra", { date: actionDate, meal_type: actionMeal });
      alert(res.message || `Extra ${actionMeal} requested!`);
      fetchLogs();
    } catch (err: any) {
      alert(err.message || "Failed to order extra meal.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!feedbackLog || !stats) return;
    
    setFeedbackLoading(true);
    try {
      // Find subscriptions first to get mess_id
      const subs = await api.get("/api/subscriptions/my-subscriptions");
      if (subs.length === 0) throw new Error("No subscription found");
      const messId = subs[0].plan.mess_id;

      const payload = {
        mess_id: messId,
        date: feedbackLog.date,
        meal_type: feedbackLog.meal_type,
        rating_taste: ratingTaste,
        rating_quantity: ratingQty,
        rating_quality: ratingQual,
        rating_packaging: ratingPack,
        rating_delivery: ratingDel,
        comment: comment
      };

      await api.post("/api/feedback", payload);
      alert("Feedback submitted successfully! Thank you.");
      setFeedbackLog(null);
      setComment('');
      fetchLogs();
    } catch (err: any) {
      alert(err.message || "Failed to submit feedback.");
    } finally {
      setFeedbackLoading(false);
    }
  };

  // Recharts Chart Configs
  const pieData = stats ? [
    { name: 'Consumed', value: stats.consumed, color: '#6366f1' },
    { name: 'Skipped', value: stats.skipped, color: '#f43f5e' },
    { name: 'Extra', value: stats.extra, color: '#10b981' }
  ] : [];

  const barData = logs.slice(0, 10).reverse().map(l => ({
    name: `${l.date.split('-')[2]}/${l.date.split('-')[1]} (${l.meal_type})`,
    statusVal: l.status === 'consumed' ? 1 : l.status === 'extra' ? 1.5 : 0
  }));

  return (
    <div className="min-h-screen pt-20 px-6 max-w-7xl mx-auto space-y-8">
      {/* Top Banner */}
      <div className="glass p-8 rounded-3xl border border-white/5 glow-indigo flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
        <div>
          <span className="text-xs uppercase bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 font-semibold px-2.5 py-1 rounded-full">Customer Dashboard</span>
          <h1 className="text-3xl font-extrabold text-white mt-3">Hello, {user?.name}</h1>
          <p className="text-gray-400 text-sm mt-1">Manage your subscriptions, skip days, payments, and menu reviews.</p>
        </div>
        
        {stats && (
          <div className="flex flex-wrap gap-4">
            <div className="bg-slate-950/60 border border-white/5 p-4 rounded-2xl flex flex-col items-center min-w-[120px]">
              <span className="text-xs text-gray-500 font-medium">Remaining Meals</span>
              <span className="text-2xl font-black text-indigo-400 mt-1">{stats.remaining}</span>
            </div>
            <div className="bg-slate-950/60 border border-white/5 p-4 rounded-2xl flex flex-col items-center min-w-[120px]">
              <span className="text-xs text-gray-500 font-medium">Pending Dues</span>
              <span className="text-2xl font-black text-rose-400 mt-1">₹{stats.dues}</span>
            </div>
            <div className="bg-slate-950/60 border border-white/5 p-4 rounded-2xl flex flex-col items-center min-w-[120px]">
              <span className="text-xs text-gray-500 font-medium">Skipped Count</span>
              <span className="text-2xl font-black text-slate-400 mt-1">{stats.skipped}</span>
            </div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex border-b border-white/5 gap-6">
        <button 
          onClick={() => setActiveTab('overview')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer ${activeTab === 'overview' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          Consumption Overview
        </button>
        <button 
          onClick={() => setActiveTab('logs')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer ${activeTab === 'logs' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          Meal Logs & Feedbacks
        </button>
        <button 
          onClick={() => setActiveTab('actions')}
          className={`pb-4 font-bold text-sm transition-all border-b-2 cursor-pointer ${activeTab === 'actions' ? 'text-indigo-400 border-indigo-500' : 'text-gray-500 border-transparent hover:text-white'}`}
        >
          Schedule Skips / Extras
        </button>
      </div>

      {loading ? (
        <div className="text-center py-20 text-gray-400">Loading your profile details...</div>
      ) : (
        <div className="space-y-8">
          {/* OVERVIEW TAB */}
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
              {/* Consumption Pie Chart */}
              <div className="lg:col-span-4 glass p-6 rounded-2xl border border-white/5 flex flex-col justify-between">
                <div>
                  <h3 className="font-bold text-lg text-white mb-1">Diet Distribution</h3>
                  <p className="text-xs text-gray-500">Breakdown of subscription meals</p>
                </div>
                {pieData.length > 0 && stats && (stats.consumed + stats.skipped + stats.extra > 0) ? (
                  <div className="h-64 flex justify-center items-center relative">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={pieData}
                          innerRadius={60}
                          outerRadius={80}
                          paddingAngle={5}
                          dataKey="value"
                        >
                          {pieData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="absolute inset-0 flex flex-col justify-center items-center">
                      <span className="text-2xl font-black text-white">{stats.consumed + stats.extra}</span>
                      <span className="text-[10px] text-gray-500 uppercase font-bold tracking-wider">Served</span>
                    </div>
                  </div>
                ) : (
                  <div className="py-20 text-center text-xs text-gray-500">No served meals yet. Check back tomorrow!</div>
                )}
                <div className="flex justify-center space-x-6 text-xs mt-2 border-t border-white/5 pt-4">
                  {pieData.map((d, i) => (
                    <div key={i} className="flex items-center space-x-1.5">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                      <span className="text-gray-400 font-medium">{d.name}: {d.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Bar Chart Logs */}
              <div className="lg:col-span-8 glass p-6 rounded-2xl border border-white/5">
                <h3 className="font-bold text-lg text-white mb-1">Recent Meal Consumption Profile</h3>
                <p className="text-xs text-gray-500 mb-6">Status indexes (1 = Consumed, 1.5 = Extra, 0 = Skipped)</p>
                {barData.length > 0 ? (
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={barData}>
                        <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
                        <YAxis stroke="#64748b" fontSize={10} domain={[0, 2]} ticks={[0, 1, 1.5]} />
                        <Tooltip cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                        <Bar dataKey="statusVal" fill="#6366f1" radius={[4, 4, 0, 0]}>
                          {barData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.statusVal === 1.5 ? '#10b981' : entry.statusVal === 1 ? '#6366f1' : '#f43f5e'} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="py-20 text-center text-xs text-gray-500">Not enough data to map trends.</div>
                )}
              </div>
            </div>
          )}

          {/* LOGS & FEEDBACK TAB */}
          {activeTab === 'logs' && (
            <div className="glass p-6 rounded-2xl border border-white/5 overflow-hidden">
              <h3 className="font-bold text-lg text-white mb-4">Meal History & Reviews</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-white/5 text-gray-500 text-xs">
                      <th className="pb-3 font-semibold uppercase">Date</th>
                      <th className="pb-3 font-semibold uppercase">Meal</th>
                      <th className="pb-3 font-semibold uppercase">Status</th>
                      <th className="pb-3 font-semibold uppercase text-right">Review Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {logs.map((log) => (
                      <tr key={log.id} className="hover:bg-white/[0.01] transition-colors">
                        <td className="py-3.5 font-medium text-white">{log.date}</td>
                        <td className="py-3.5 capitalize text-gray-400">{log.meal_type}</td>
                        <td className="py-3.5">
                          <span className={`px-2 py-0.5 text-xs rounded-full border ${
                            log.status === 'consumed' ? 'bg-indigo-500/10 border-indigo-500/20 text-indigo-300' :
                            log.status === 'extra' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300' :
                            'bg-rose-500/10 border-rose-500/20 text-rose-300'
                          }`}>
                            {log.status}
                          </span>
                        </td>
                        <td className="py-3.5 text-right">
                          {log.status !== 'skipped' ? (
                            log.feedback_id ? (
                              <span className="text-xs text-emerald-400 font-semibold flex items-center justify-end space-x-1">
                                <MessageSquareHeart className="h-3.5 w-3.5" />
                                <span>Feedback Left</span>
                              </span>
                            ) : (
                              <button 
                                onClick={() => setFeedbackLog(log)}
                                className="px-3 py-1 text-xs font-bold bg-indigo-600/20 hover:bg-indigo-600 border border-indigo-500/30 text-indigo-300 hover:text-white rounded-lg transition-all cursor-pointer"
                              >
                                Rate Meal
                              </button>
                            )
                          ) : (
                            <span className="text-xs text-gray-600">—</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* SKIP / EXTRA TAB */}
          {activeTab === 'actions' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              {/* Skip Form */}
              <div className="glass p-6 rounded-2xl border border-white/5">
                <div className="flex items-center space-x-2.5 mb-2">
                  <div className="p-2 rounded bg-rose-500/10 text-rose-400">
                    <Ban className="h-5 w-5" />
                  </div>
                  <h3 className="font-bold text-lg text-white">Schedule Skip Request</h3>
                </div>
                <p className="text-xs text-gray-500 mb-6">Skip future meals to automatically save and refund your remaining plan balance.</p>

                <form onSubmit={handleSkipSubmit} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Target Date</label>
                    <input 
                      type="date" 
                      value={actionDate}
                      onChange={(e) => setActionDate(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Meal Period</label>
                    <select 
                      value={actionMeal} 
                      onChange={(e) => setActionMeal(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm"
                    >
                      <option value="lunch">Lunch Only</option>
                      <option value="dinner">Dinner Only</option>
                    </select>
                  </div>
                  <button 
                    type="submit" 
                    disabled={actionLoading}
                    className="w-full py-2.5 bg-rose-600 hover:bg-rose-500 disabled:bg-rose-600/50 text-white font-bold rounded-xl shadow-lg transition-all cursor-pointer text-sm"
                  >
                    {actionLoading ? "Saving request..." : "Schedule Skip"}
                  </button>
                </form>
              </div>

              {/* Extra Meal Form */}
              <div className="glass p-6 rounded-2xl border border-white/5">
                <div className="flex items-center space-x-2.5 mb-2">
                  <div className="p-2 rounded bg-emerald-500/10 text-emerald-400">
                    <ArrowUpRight className="h-5 w-5" />
                  </div>
                  <h3 className="font-bold text-lg text-white">Order Extra Meal</h3>
                </div>
                <p className="text-xs text-gray-500 mb-6">Need more headcounts? Request an extra box. Charge is auto-deducted from remaining, or logged as dues.</p>

                <form onSubmit={handleExtraSubmit} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Target Date</label>
                    <input 
                      type="date" 
                      value={actionDate}
                      onChange={(e) => setActionDate(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-400 mb-1">Meal Period</label>
                    <select 
                      value={actionMeal} 
                      onChange={(e) => setActionMeal(e.target.value)}
                      className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm"
                    >
                      <option value="lunch">Lunch Only</option>
                      <option value="dinner">Dinner Only</option>
                    </select>
                  </div>
                  <button 
                    type="submit" 
                    disabled={actionLoading}
                    className="w-full py-2.5 bg-emerald-600 hover:bg-emerald-500 disabled:bg-emerald-600/50 text-white font-bold rounded-xl shadow-lg transition-all cursor-pointer text-sm"
                  >
                    {actionLoading ? "Ordering..." : "Request Extra"}
                  </button>
                </form>
              </div>
            </div>
          )}
        </div>
      )}

      {/* FEEDBACK OVERLAY FORM */}
      {feedbackLog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass max-w-md w-full p-8 rounded-3xl border border-white/10 relative glow-indigo animate-in fade-in zoom-in-95 duration-150">
            <div className="flex justify-between items-start mb-6">
              <div>
                <h3 className="text-xl font-bold text-white">Rate Meal Experience</h3>
                <p className="text-xs text-gray-500 mt-1">Review for {feedbackLog.meal_type} on {feedbackLog.date}</p>
              </div>
              <button 
                type="button" 
                onClick={() => setFeedbackLog(null)}
                className="p-1 rounded bg-white/5 text-gray-400 hover:text-white"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleFeedbackSubmit} className="space-y-4">
              {/* Star Ratings */}
              {[
                { label: 'Taste', val: ratingTaste, setter: setRatingTaste },
                { label: 'Quantity', val: ratingQty, setter: setRatingQty },
                { label: 'Quality', val: ratingQual, setter: setRatingQual },
                { label: 'Packaging', val: ratingPack, setter: setRatingPack },
                { label: 'Delivery speed', val: ratingDel, setter: setRatingDel }
              ].map((item, idx) => (
                <div key={idx} className="flex items-center justify-between">
                  <span className="text-sm text-gray-400 font-semibold">{item.label}</span>
                  <div className="flex space-x-1.5">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        type="button"
                        key={star}
                        onClick={() => item.setter(star)}
                        className="p-0.5 focus:outline-none transition-transform active:scale-95"
                      >
                        <Star className={`h-5 w-5 ${star <= item.val ? 'fill-amber-400 text-amber-400' : 'text-slate-600'}`} />
                      </button>
                    ))}
                  </div>
                </div>
              ))}

              <div className="pt-2">
                <label className="block text-sm font-semibold text-gray-300 mb-1.5">Comments / Complaints</label>
                <textarea 
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  rows={3}
                  className="block w-full px-4 py-2.5 bg-slate-900 border border-white/10 rounded-xl text-white text-sm focus:outline-none focus:border-indigo-500 placeholder-gray-600"
                  placeholder="The food was great, but delivery was slightly delayed..."
                />
              </div>

              <button 
                type="submit" 
                disabled={feedbackLoading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 text-white font-bold rounded-xl shadow-lg transition-all mt-4 cursor-pointer text-sm"
              >
                {feedbackLoading ? "Submitting analysis..." : "Submit Review"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
export default CustomerDashboard;
