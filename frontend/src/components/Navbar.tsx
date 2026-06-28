import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LogOut, User, Coffee, ShoppingBag } from 'lucide-react';

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'owner':
        return <span className="px-2 py-0.5 text-xs bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 rounded-full font-medium uppercase">Owner</span>;
      case 'staff':
        return <span className="px-2 py-0.5 text-xs bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 rounded-full font-medium uppercase">Staff</span>;
      default:
        return <span className="px-2 py-0.5 text-xs bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded-full font-medium uppercase">Customer</span>;
    }
  };

  return (
    <nav className="glass fixed top-0 left-0 w-full h-16 z-50 px-6 flex items-center justify-between border-b border-white/5">
      <div className="flex items-center space-x-3">
        <Link to="/" className="flex items-center space-x-2 text-indigo-400 hover:text-indigo-300 transition-colors">
          <Coffee className="h-7 w-7 text-indigo-400" />
          <span className="font-extrabold text-xl tracking-tight text-white bg-clip-text">
            Mess<span className="text-indigo-400">Mate</span>
          </span>
        </Link>
      </div>

      <div className="flex items-center space-x-6">
        {user ? (
          <>
            <div className="hidden md:flex items-center space-x-4">
              {user.role === 'customer' && (
                <Link to="/" className="flex items-center space-x-1.5 text-sm text-gray-400 hover:text-indigo-400 transition-colors">
                  <ShoppingBag className="h-4 w-4" />
                  <span>Marketplace</span>
                </Link>
              )}
              {user.role === 'customer' && (
                <Link to="/customer" className="text-sm text-gray-400 hover:text-indigo-400 transition-colors">
                  Dashboard
                </Link>
              )}
              {user.role === 'owner' && (
                <Link to="/owner" className="text-sm text-gray-400 hover:text-indigo-400 transition-colors">
                  Admin Dashboard
                </Link>
              )}
              {user.role === 'staff' && (
                <Link to="/staff" className="text-sm text-gray-400 hover:text-indigo-400 transition-colors">
                  Deliveries
                </Link>
              )}
            </div>

            <div className="flex items-center space-x-3 border-l border-white/10 pl-6">
              <div className="flex flex-col items-end">
                <span className="text-sm font-semibold text-white">{user.name}</span>
                <div className="flex items-center space-x-1.5 mt-0.5">
                  {getRoleBadge(user.role)}
                </div>
              </div>
              
              <div className="h-10 w-10 rounded-full bg-slate-800 flex items-center justify-center border border-white/10 text-indigo-400">
                <User className="h-5 w-5" />
              </div>

              <button
                onClick={handleLogout}
                className="p-2 rounded-lg text-gray-400 hover:text-rose-400 hover:bg-rose-500/10 transition-all ml-2"
                title="Log Out"
              >
                <LogOut className="h-5 w-5" />
              </button>
            </div>
          </>
        ) : (
          <div className="flex items-center space-x-4">
            <Link to="/login" className="text-sm font-semibold text-gray-400 hover:text-white transition-colors">
              Login
            </Link>
            <Link
              to="/register"
              className="px-4 py-2 text-sm font-bold bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg shadow-lg hover:shadow-indigo-600/20 transition-all"
            >
              Sign Up
            </Link>
          </div>
        )}
      </div>
    </nav>
  );
};
export default Navbar;
