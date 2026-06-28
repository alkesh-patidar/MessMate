import React, { useState, useEffect } from 'react';
import { api } from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { CheckCircle, Phone, MapPin, Truck, MessageSquareCheck, RefreshCw } from 'lucide-react';

interface Delivery {
  id: number;
  meal_log_id: number;
  date: string;
  meal_type: string;
  customer_name: string;
  customer_address: string;
  customer_phone: string;
  status: string;
  collected_tiffins: boolean;
  notes: string | null;
}

export const StaffDashboard: React.FC = () => {
  const { user } = useAuth();
  const [deliveries, setDeliveries] = useState<Delivery[]>([]);
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  useEffect(() => {
    fetchDeliveries();
  }, []);

  const fetchDeliveries = async () => {
    setLoading(true);
    try {
      const data = await api.get("/api/deliveries");
      setDeliveries(data);
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  const handleUpdateStatus = async (dId: number, status: string, collected: boolean, notes: string) => {
    setUpdatingId(dId);
    try {
      const payload = {
        status,
        collected_tiffins: collected,
        notes: notes || undefined
      };
      await api.put(`/api/deliveries/${dId}`, payload);
      alert("Delivery status updated successfully!");
      fetchDeliveries();
    } catch (err: any) {
      alert(err.message || "Failed to update delivery");
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="min-h-screen pt-20 px-6 max-w-lg mx-auto space-y-6">
      <div className="glass p-6 rounded-2xl border border-white/5 flex justify-between items-center">
        <div>
          <span className="text-xs uppercase bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-semibold px-2.5 py-0.5 rounded-full">Delivery Staff View</span>
          <h1 className="text-xl font-bold text-white mt-2">{user?.name}</h1>
          <p className="text-xs text-gray-500">Route details and empty box collection</p>
        </div>
        <button 
          onClick={fetchDeliveries}
          className="p-2 rounded bg-slate-900 border border-white/5 text-gray-400 hover:text-white"
        >
          <RefreshCw className="h-4 w-4" />
        </button>
      </div>

      <div className="space-y-4">
        <h2 className="text-base font-bold text-white flex items-center space-x-2">
          <Truck className="h-4 w-4 text-indigo-400" />
          <span>My Delivery Tasks ({deliveries.length})</span>
        </h2>

        {loading ? (
          <div className="text-center py-20 text-gray-400 text-sm">Fetching route schedule...</div>
        ) : deliveries.length === 0 ? (
          <div className="text-center py-20 text-gray-400 text-sm">No pending deliveries assigned for today.</div>
        ) : (
          <div className="space-y-4">
            {deliveries.map((del) => {
              const [collected, setCollected] = useState(del.collected_tiffins);
              const [notes, setNotes] = useState(del.notes || '');

              return (
                <div key={del.id} className="glass p-5 rounded-2xl border border-white/5 space-y-4 hover:border-indigo-500/30 transition-all">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-bold text-white text-base">{del.customer_name}</h3>
                      <span className="text-[10px] text-indigo-400 font-semibold uppercase">{del.meal_type} Box</span>
                    </div>
                    
                    <span className={`text-[10px] px-2 py-0.5 border rounded-full capitalize font-semibold ${
                      del.status === 'delivered' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' :
                      del.status === 'assigned' || del.status === 'in_transit' ? 'bg-indigo-500/10 border-indigo-500/20 text-indigo-400' :
                      'bg-rose-500/10 border-rose-500/20 text-rose-400'
                    }`}>
                      {del.status}
                    </span>
                  </div>

                  <div className="text-xs space-y-2 border-t border-b border-white/5 py-3">
                    <div className="flex items-start space-x-1.5 text-gray-300">
                      <MapPin className="h-4 w-4 shrink-0 text-slate-500" />
                      <span>{del.customer_address}</span>
                    </div>
                    <div className="flex items-center space-x-1.5 text-gray-300">
                      <Phone className="h-4 w-4 text-slate-500" />
                      <a href={`tel:${del.customer_phone}`} className="hover:text-indigo-400 transition-colors font-medium">{del.customer_phone}</a>
                    </div>
                  </div>

                  {del.status !== 'delivered' ? (
                    <div className="space-y-4 pt-1">
                      {/* Checkbox for Empty Tiffins */}
                      <div className="flex items-center space-x-2.5">
                        <input 
                          type="checkbox"
                          id={`tiffin-${del.id}`}
                          checked={collected}
                          onChange={(e) => setCollected(e.target.checked)}
                          className="rounded bg-slate-900 border-white/10 text-indigo-600 focus:ring-0"
                        />
                        <label htmlFor={`tiffin-${del.id}`} className="text-xs text-gray-300 font-medium cursor-pointer">Collected empty tiffin box</label>
                      </div>

                      {/* Drop Notes */}
                      <div>
                        <input 
                          type="text"
                          placeholder="Delivery notes (e.g. left with guard)..."
                          value={notes}
                          onChange={(e) => setNotes(e.target.value)}
                          className="block w-full px-3 py-2 bg-slate-900 border border-white/10 rounded-lg text-xs text-white placeholder-gray-600 focus:outline-none"
                        />
                      </div>

                      {/* Actions */}
                      <div className="flex gap-3 pt-1">
                        <button
                          onClick={() => handleUpdateStatus(del.id, 'delivered', collected, notes)}
                          disabled={updatingId === del.id}
                          className="flex-1 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 text-white text-xs font-bold rounded-lg shadow transition-all cursor-pointer flex items-center justify-center space-x-1"
                        >
                          <CheckCircle className="h-3.5 w-3.5" />
                          <span>Mark Delivered</span>
                        </button>
                        <button
                          onClick={() => handleUpdateStatus(del.id, 'failed', collected, notes)}
                          disabled={updatingId === del.id}
                          className="px-3 py-2 bg-rose-600/10 hover:bg-rose-600/20 border border-rose-500/20 text-rose-300 text-xs font-bold rounded-lg transition-all"
                        >
                          Failed
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="text-xs text-gray-500 flex items-center space-x-1.5 pt-1">
                      <MessageSquareCheck className="h-4 w-4 text-emerald-500" />
                      <span>Dropped off successfully. Notes: {del.notes || "None"}</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
export default StaffDashboard;
