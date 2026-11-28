import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bell, CheckCircle2, Mail, RotateCcw, SlidersHorizontal } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { NotificationRecord, NotificationSettings, UserPreference } from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { LeftSidebar } from "@/components/layout/LeftSidebar";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function SettingsPage() {
  const { user, toggleTheme } = useAuth();
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState<"preferences" | "notifications">(
    searchParams.get("tab") === "notifications" ? "notifications" : "preferences"
  );

  const [pref, setPref] = useState<UserPreference | null>(null);
  const [notif, setNotif] = useState<NotificationSettings>({
    notification_email: "",
    email_verified: false,
    daily_digest_enabled: true,
    digest_time: "08:00",
    timezone: "Asia/Kolkata",
    breaking_alerts_enabled: true,
    preferred_categories: ["ai-news", "ai-tools", "agentic-ai", "product-management"],
    max_articles: 8,
    frequency: "daily",
    unsubscribed: false,
  });
  const [message, setMessage] = useState<string | null>(null);

  const { data: history, refetch: refetchHistory } = useQuery({
    queryKey: ["notifications-history", user?.id],
    queryFn: async () => (await api.get<NotificationRecord[]>("/notifications")).data,
    enabled: Boolean(user),
  });

  useEffect(() => {
    if (!user) return;
    api.get<UserPreference>("/preferences").then(({ data }) => {
      setPref(data);
      setNotif(data.notification_settings);
    });
  }, [user]);

  const handleSaveNotif = async (e: React.FormEvent) => {
    e.preventDefault();
    const { data } = await api.put<NotificationSettings>("/notifications/settings", notif);
    setNotif(data);
    setMessage("Notification settings saved.");
  };

  const handleVerifyEmail = async () => {
    if (!notif.notification_email.trim()) return;
    const { data } = await api.post<NotificationSettings>("/notifications/verify-email", {
      email: notif.notification_email.trim(),
    });
    setNotif(data);
    setMessage("Notification email verified and enabled.");
  };

  const handleTestEmail = async () => {
    try {
      const { data } = await api.post<NotificationRecord>("/notifications/test-email");
      refetchHistory();
      setMessage(
        data.delivery_status === "sent"
          ? "Test email delivered via Resend!"
          : `Test email recorded (${data.delivery_status}): ${data.error_message || "Check Resend API key"}`
      );
    } catch (err: unknown) {
      setMessage((err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || "Verify email first.");
    }
  };

  const handleResetPersonalization = async () => {
    const { data } = await api.post<UserPreference>("/preferences/reset");
    setPref(data);
    setMessage("Personalization weights and hidden topics have been reset.");
  };

  if (!user) {
    return (
      <div className="min-h-screen bg-background">
        <TopNav />
        <main className="mx-auto max-w-xl px-4 pt-12">
          <Card className="p-8 text-center">
            <p className="font-bold">Sign in to manage your preferences and notifications</p>
            <Button size="sm" asChild className="mt-4">
              <Link to="/login">Sign in</Link>
            </Button>
          </Card>
        </main>
        <MobileBottomNav />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-10">
      <TopNav />
      <main className="mx-auto flex max-w-7xl gap-6 px-3 pt-5 sm:px-5">
        <LeftSidebar />
        <div className="min-w-0 flex-1 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex gap-2">
              <Button
                variant={tab === "preferences" ? "default" : "outline"}
                size="sm"
                onClick={() => setTab("preferences")}
                className="rounded-full"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
                <span>Personalization</span>
              </Button>
              <Button
                variant={tab === "notifications" ? "default" : "outline"}
                size="sm"
                onClick={() => setTab("notifications")}
                className="rounded-full"
              >
                <Bell className="h-3.5 w-3.5" />
                <span>Email Digests &amp; Alerts</span>
              </Button>
            </div>

            <Button variant="outline" size="sm" onClick={toggleTheme}>
              Switch Light / Dark Theme
            </Button>
          </div>

          {message && (
            <div className="rounded-lg border border-primary/25 bg-accent px-4 py-2 text-xs font-semibold text-accent-foreground">
              {message}
            </div>
          )}

          {tab === "preferences" ? (
            <Card className="p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h1 className="text-lg font-extrabold">{user.name}</h1>
                  <p className="text-xs text-muted-foreground">{user.email} &bull; {pref?.role}</p>
                </div>
                <Button size="sm" asChild>
                  <Link to="/onboarding">Edit Interests &amp; Followed Topics</Link>
                </Button>
              </div>

              {pref && (
                <div className="grid gap-4 sm:grid-cols-2 text-xs">
                  <div className="rounded-lg bg-secondary/50 p-3.5">
                    <div className="font-bold mb-1.5">Active Interests</div>
                    <div className="flex flex-wrap gap-1.5">
                      {pref.interests.map((i) => (
                        <Badge key={i} variant="secondary">
                          {i}
                        </Badge>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg bg-secondary/50 p-3.5">
                    <div className="font-bold mb-1.5">Followed Companies &amp; Tools</div>
                    <div className="flex flex-wrap gap-1.5">
                      {[...pref.followed_companies, ...pref.followed_tools].map((x) => (
                        <Badge key={x} variant="outline">
                          {x}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              <div className="pt-2 border-t border-border flex items-center justify-between">
                <div>
                  <div className="text-sm font-bold">Reset Personalization Learning</div>
                  <p className="text-xs text-muted-foreground">
                    Clears learned topic weights, hidden topics, and article feedback history.
                  </p>
                </div>
                <Button variant="outline" size="sm" onClick={handleResetPersonalization}>
                  <RotateCcw className="h-3.5 w-3.5" />
                  <span>Reset</span>
                </Button>
              </div>
            </Card>
          ) : (
            <div className="space-y-5">
              <Card className="p-6">
                <h2 className="flex items-center gap-2 text-base font-extrabold mb-4">
                  <Mail className="h-4 w-4 text-primary" />
                  <span>Daily Digest &amp; Breaking Alert Settings</span>
                </h2>
                <form onSubmit={handleSaveNotif} className="space-y-4">
                  <div className="grid gap-3 sm:grid-cols-3 items-end">
                    <div className="sm:col-span-2">
                      <label className="text-xs font-bold">Notification Email</label>
                      <Input
                        type="email"
                        value={notif.notification_email}
                        onChange={(e) => setNotif({ ...notif, notification_email: e.target.value })}
                        placeholder="you@example.com"
                        className="mt-1"
                      />
                    </div>
                    <Button type="button" variant="outline" onClick={handleVerifyEmail}>
                      {notif.email_verified ? (
                        <>
                          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                          <span>Verified</span>
                        </>
                      ) : (
                        <span>Verify Email</span>
                      )}
                    </Button>
                  </div>

                  <div className="grid gap-4 sm:grid-cols-3">
                    <div>
                      <label className="text-xs font-bold">Digest Time</label>
                      <Input
                        type="time"
                        value={notif.digest_time}
                        onChange={(e) => setNotif({ ...notif, digest_time: e.target.value })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-bold">Timezone</label>
                      <Input
                        value={notif.timezone}
                        onChange={(e) => setNotif({ ...notif, timezone: e.target.value })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-bold">Max Articles</label>
                      <Input
                        type="number"
                        min={3}
                        max={15}
                        value={notif.max_articles}
                        onChange={(e) => setNotif({ ...notif, max_articles: Number(e.target.value) })}
                        className="mt-1"
                      />
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-5 text-xs font-medium">
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={notif.daily_digest_enabled}
                        onChange={(e) => setNotif({ ...notif, daily_digest_enabled: e.target.checked })}
                      />
                      <span>Daily Email Digest</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={notif.breaking_alerts_enabled}
                        onChange={(e) => setNotif({ ...notif, breaking_alerts_enabled: e.target.checked })}
                      />
                      <span>Important Breaking News Alerts</span>
                    </label>
                  </div>

                  <div className="flex flex-wrap gap-2 pt-2">
                    <Button type="submit">Save Notification Settings</Button>
                    <Button type="button" variant="outline" onClick={handleTestEmail}>
                      Send Test Digest
                    </Button>
                  </div>
                </form>
              </Card>

              <Card className="p-5">
                <h3 className="text-sm font-bold mb-3">Notification Delivery History</h3>
                {!history || history.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No email notifications recorded yet.</p>
                ) : (
                  <div className="space-y-2">
                    {history.map((rec) => (
                      <div key={rec.id} className="flex items-center justify-between rounded-lg border border-border px-3 py-2 text-xs">
                        <div>
                          <div className="font-semibold">{rec.subject}</div>
                          <div className="text-muted-foreground">
                            {rec.notification_type} &bull; {new Date(rec.created_at).toLocaleString()}
                          </div>
                        </div>
                        <Badge variant={rec.delivery_status === "sent" ? "default" : "outline"}>
                          {rec.delivery_status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          )}
        </div>
      </main>
      <MobileBottomNav />
    </div>
  );
}
