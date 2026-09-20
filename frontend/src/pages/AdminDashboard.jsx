import React, { useEffect, useState } from "react";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import Badge from "../components/common/Badge";
import StatCard from "../components/StatCard";
import { formatDate } from "../utils/formatters";
import { Users, FileText, Activity, ShieldAlert, Trash2, Cpu, HardDrive, Database, Brain } from "lucide-react";

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionMessage, setActionMessage] = useState(null);

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [statsRes, usersRes] = await Promise.all([
        axiosInstance.get("/api/admin/dashboard"),
        axiosInstance.get("/api/admin/users")
      ]);
      setStats(statsRes.data);
      setUsers(usersRes.data);
    } catch (err) {
      console.error(err);
      setError("Failed to load administrative analytics.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteUser = async (userId) => {
    if (!window.confirm("Are you sure you want to permanently delete this user? All their submissions and profile signature will be deleted.")) {
      return;
    }
    setActionMessage(null);
    try {
      await axiosInstance.delete(`/api/admin/users/${userId}`);
      setUsers(users.filter(u => u.id !== userId));
      setActionMessage({ type: "success", text: "User successfully purged from the platform." });
      // Refresh stats
      const statsRes = await axiosInstance.get("/api/admin/dashboard");
      setStats(statsRes.data);
    } catch (err) {
      console.error(err);
      setActionMessage({ type: "error", text: "Failed to purge user records." });
    }
  };

  if (isLoading) {
    return (
      <div className="h-[80vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="max-w-2xl mx-auto py-10 space-y-6">
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs text-center">
          {error || "Unable to retrieve platform logs."}
        </div>
        <div className="text-center">
          <Button onClick={fetchAdminData}>Retry Connection</Button>
        </div>
      </div>
    );
  }

  const {
    total_users,
    total_submissions,
    active_students_count,
    active_teachers_count,
    average_ai_score_platform,
    system_status
  } = stats;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
          Admin Console
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Platform-wide operations, metrics, and systems check.
        </p>
      </div>

      {actionMessage && (
        <div className={`p-4 rounded-xl text-xs flex justify-between items-center ${
          actionMessage.type === "success" 
            ? "bg-emerald-500/10 border border-emerald-500/20 text-emerald-400" 
            : "bg-red-500/10 border border-red-500/20 text-red-400"
        }`}>
          <span>{actionMessage.text}</span>
          <button onClick={() => setActionMessage(null)} className="font-bold underline hover:opacity-85 cursor-pointer">Dismiss</button>
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Platform Users"
          value={total_users}
          subtitle={`Students: ${active_students_count} | Teachers: ${active_teachers_count}`}
          icon={<Users size={20} />}
          color="bg-indigo-600/20 text-indigo-400 border border-indigo-500/20 shadow-md"
        />
        <StatCard
          title="Total Scans Audited"
          value={total_submissions}
          icon={<FileText size={20} />}
          color="bg-purple-600 shadow-purple-600/20 shadow-md"
        />
        <StatCard
          title="Avg AI Probability"
          value={`${average_ai_score_platform.toFixed(1)}%`}
          icon={<ShieldAlert size={20} />}
          color="bg-red-650 shadow-red-650/20 shadow-md"
        />
        <StatCard
          title="Systems Diagnostic"
          value="Healthy"
          subtitle="Online & Calibrated"
          icon={<Activity size={20} />}
          color="bg-emerald-600/20 text-emerald-400 border border-emerald-500/20 shadow-md"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* User control card */}
        <div className="lg:col-span-2">
          <Card title="User Control" subtitle="Platform accounts management and record control">
            {users.length === 0 ? (
              <p className="text-slate-500 text-xs text-center py-6">No users found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs md:text-sm">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                      <th className="py-4 px-2">User</th>
                      <th className="py-4 px-2">Role</th>
                      <th className="py-4 px-2">Created On</th>
                      <th className="py-4 px-2 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-850 text-slate-350">
                    {users.map((u) => {
                      const badgeVariant = 
                        u.role === "admin" 
                          ? "danger" 
                          : u.role === "teacher" 
                            ? "warning" 
                            : "info";

                      return (
                        <tr key={u.id} className="hover:bg-slate-900/35 transition-colors">
                          <td className="py-4 px-2">
                            <div className="font-semibold text-slate-200">{u.name}</div>
                            <div className="text-[10px] text-slate-500">{u.email}</div>
                          </td>
                          <td className="py-4 px-2">
                            <Badge variant={badgeVariant} className="capitalize">
                              {u.role}
                            </Badge>
                          </td>
                          <td className="py-4 px-2">{formatDate(u.created_at)}</td>
                          <td className="py-4 px-2 text-right">
                            {u.role !== "admin" && (
                              <Button 
                                variant="danger" 
                                size="sm" 
                                className="!p-2"
                                onClick={() => handleDeleteUser(u.id)}
                              >
                                <Trash2 size={14} />
                              </Button>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        {/* System telemetry card */}
        <div>
          <Card title="Systems Telemetry" subtitle="Server resource consumption diagnostics">
            <div className="space-y-6">
              
              {/* CPU Usage */}
              <div>
                <div className="flex justify-between items-center text-xs mb-2">
                  <span className="text-slate-400 flex items-center gap-2"><Cpu size={14} /> CPU Usage</span>
                  <span className="font-bold text-slate-200">{system_status?.cpu_usage_pct.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-slate-950/80 rounded-full h-1.5 overflow-hidden border border-slate-850">
                  <div 
                    className="bg-indigo-500 h-full rounded-full transition-all duration-500" 
                    style={{ width: `${Math.min(100, Math.max(2, system_status?.cpu_usage_pct || 0))}%` }}
                  />
                </div>
              </div>

              {/* Memory Usage */}
              <div>
                <div className="flex justify-between items-center text-xs mb-2">
                  <span className="text-slate-400 flex items-center gap-2"><HardDrive size={14} /> Memory Allocation</span>
                  <span className="font-bold text-slate-200">{system_status?.memory_usage_pct.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-slate-950/80 rounded-full h-1.5 overflow-hidden border border-slate-850">
                  <div 
                    className="bg-purple-500 h-full rounded-full transition-all duration-500" 
                    style={{ width: `${Math.min(100, Math.max(2, system_status?.memory_usage_pct || 0))}%` }}
                  />
                </div>
              </div>

              <hr className="border-slate-850" />

              {/* Service Status */}
              <div className="space-y-3.5">
                <div className="flex justify-between items-center text-xs">
                  <span className="text-slate-400 flex items-center gap-2"><Database size={14} /> MongoDB Connection</span>
                  <Badge variant={system_status?.database_connected ? "success" : "danger"}>
                    {system_status?.database_connected ? "Connected" : "Offline"}
                  </Badge>
                </div>

                <div className="flex justify-between items-center text-xs">
                  <span className="text-slate-400 flex items-center gap-2"><Brain size={14} /> AI Transformer Models</span>
                  <Badge variant={system_status?.transformer_model_loaded ? "success" : "warning"}>
                    {system_status?.transformer_model_loaded ? "Active (Warm)" : "Not Loaded"}
                  </Badge>
                </div>
              </div>

              <p className="text-[10px] text-slate-500 text-center italic mt-4 leading-relaxed">
                Platform endpoints are running asynchronously with lazy-loaded fallback architectures enabled.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
