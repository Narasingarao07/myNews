import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { UserPreference } from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

const AI_INTEREST_OPTIONS = [
  "AI Tools",
  "Generative AI",
  "Agentic AI",
  "AI Development",
  "New AI Models",
  "AI Research",
  "Open-source AI",
  "AI Automation",
];

const PM_INTEREST_OPTIONS = [
  "Product Strategy",
  "Product Discovery",
  "Product Analytics",
  "Product Growth",
  "AI-powered Product Management",
  "Product Launches",
  "Product Management Frameworks",
];

const OTHER_INTEREST_OPTIONS = [
  "Startups",
  "Technology",
  "Business Strategies",
  "Industry Developments",
];

const COMPANY_SUGGESTIONS = ["OpenAI", "Anthropic", "Google DeepMind", "Microsoft", "NVIDIA", "Hugging Face", "Meta", "Vercel"];
const TOOL_SUGGESTIONS = ["Cursor", "Claude Code", "LangGraph", "ChatGPT", "Gemini", "MCP", "CrewAI", "Perplexity"];

export function OnboardingPage() {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const [role, setRole] = useState("Student interested in AI and Product Management");
  const [experienceLevel, setExperienceLevel] = useState("Early Career / Student");
  const [interests, setInterests] = useState<string[]>([
    "AI Tools",
    "Generative AI",
    "Agentic AI",
    "AI Development",
    "New AI Models",
    "Product Strategy",
    "Product Discovery",
    "AI-powered Product Management",
    "Product Launches",
  ]);
  const [followedCompanies, setFollowedCompanies] = useState<string[]>(["OpenAI", "Anthropic", "Google DeepMind", "Hugging Face"]);
  const [followedTools, setFollowedTools] = useState<string[]>(["Cursor", "Claude Code", "LangGraph", "ChatGPT"]);
  const [customKeywordInput, setCustomKeywordInput] = useState("");
  const [customKeywords, setCustomKeywords] = useState<string[]>([]);
  const [excludedInput, setExcludedInput] = useState("");
  const [excludedTopics, setExcludedTopics] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!user) return;
    api
      .get<UserPreference>("/preferences")
      .then(({ data }) => {
        setRole(data.role);
        setExperienceLevel(data.experience_level);
        if (data.interests.length) setInterests(data.interests);
        if (data.followed_companies.length) setFollowedCompanies(data.followed_companies);
        if (data.followed_tools.length) setFollowedTools(data.followed_tools);
        setCustomKeywords(data.custom_keywords || []);
        setExcludedTopics(data.excluded_topics || []);
      })
      .catch(() => {});
  }, [user]);

  const toggleItem = (list: string[], setter: React.Dispatch<React.SetStateAction<string[]>>, value: string) => {
    setter(list.includes(value) ? list.filter((x) => x !== value) : [...list, value]);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put("/preferences", {
        role,
        experience_level: experienceLevel,
        interests,
        followed_companies: followedCompanies,
        followed_tools: followedTools,
        custom_keywords: customKeywords,
        excluded_topics: excludedTopics,
        complete_onboarding: true,
      });
      await refreshUser();
      navigate("/");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-background pb-12">
      <TopNav />
      <main className="mx-auto max-w-3xl px-4 pt-6">
        <Card className="p-6 sm:p-8">
          <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-wider">
            <Sparkles className="h-4 w-4" />
            <span>Personalize Your MyNews Feed</span>
          </div>
          <h1 className="mt-1 text-2xl font-extrabold">Tell us what matters to you</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            We use these preferences to rank relevance and explain why each article is worth reading.
          </p>

          <form onSubmit={handleSave} className="mt-6 space-y-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-bold uppercase text-muted-foreground">Your Role</label>
                <Input value={role} onChange={(e) => setRole(e.target.value)} className="mt-1.5" />
              </div>
              <div>
                <label className="text-xs font-bold uppercase text-muted-foreground">Experience Level</label>
                <select
                  value={experienceLevel}
                  onChange={(e) => setExperienceLevel(e.target.value)}
                  className="mt-1.5 h-9 w-full rounded-lg border border-input bg-background px-3 text-sm"
                >
                  <option>Early Career / Student</option>
                  <option>Mid-Level Builder / PM</option>
                  <option>Senior / Lead</option>
                  <option>Founder / Executive</option>
                </select>
              </div>
            </div>

            {[
              { title: "AI Interests", items: AI_INTEREST_OPTIONS },
              { title: "Product Management Interests", items: PM_INTEREST_OPTIONS },
              { title: "Other Interests", items: OTHER_INTEREST_OPTIONS },
            ].map((group) => (
              <div key={group.title}>
                <h2 className="text-sm font-bold mb-2">{group.title}</h2>
                <div className="flex flex-wrap gap-2">
                  {group.items.map((item) => {
                    const selected = interests.includes(item);
                    return (
                      <button
                        key={item}
                        type="button"
                        onClick={() => toggleItem(interests, setInterests, item)}
                        className={cn(
                          "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition",
                          selected
                            ? "border-primary bg-primary text-primary-foreground"
                            : "border-border bg-secondary/50 hover:bg-secondary"
                        )}
                      >
                        {selected && <Check className="h-3 w-3" />}
                        <span>{item}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}

            <div>
              <h2 className="text-sm font-bold mb-2">Followed AI Companies</h2>
              <div className="flex flex-wrap gap-2">
                {COMPANY_SUGGESTIONS.map((c) => {
                  const selected = followedCompanies.includes(c);
                  return (
                    <button
                      key={c}
                      type="button"
                      onClick={() => toggleItem(followedCompanies, setFollowedCompanies, c)}
                      className={cn(
                        "rounded-full border px-3 py-1 text-xs font-medium",
                        selected ? "border-primary bg-accent text-accent-foreground font-semibold" : "border-border"
                      )}
                    >
                      {c}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <h2 className="text-sm font-bold mb-2">Followed AI Tools</h2>
              <div className="flex flex-wrap gap-2">
                {TOOL_SUGGESTIONS.map((t) => {
                  const selected = followedTools.includes(t);
                  return (
                    <button
                      key={t}
                      type="button"
                      onClick={() => toggleItem(followedTools, setFollowedTools, t)}
                      className={cn(
                        "rounded-full border px-3 py-1 text-xs font-medium",
                        selected ? "border-primary bg-accent text-accent-foreground font-semibold" : "border-border"
                      )}
                    >
                      {t}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-bold">Custom Keywords</label>
                <div className="mt-1.5 flex gap-2">
                  <Input
                    value={customKeywordInput}
                    onChange={(e) => setCustomKeywordInput(e.target.value)}
                    placeholder="e.g., MCP, RAG, pricing"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      if (customKeywordInput.trim()) {
                        setCustomKeywords([...customKeywords, customKeywordInput.trim()]);
                        setCustomKeywordInput("");
                      }
                    }}
                  >
                    Add
                  </Button>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {customKeywords.map((kw) => (
                    <span
                      key={kw}
                      onClick={() => setCustomKeywords(customKeywords.filter((k) => k !== kw))}
                      className="cursor-pointer rounded-full bg-secondary px-2.5 py-0.5 text-xs"
                    >
                      {kw} &times;
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <label className="text-xs font-bold">Exclude Unwanted Topics</label>
                <div className="mt-1.5 flex gap-2">
                  <Input
                    value={excludedInput}
                    onChange={(e) => setExcludedInput(e.target.value)}
                    placeholder="e.g., crypto, gaming"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      if (excludedInput.trim()) {
                        setExcludedTopics([...excludedTopics, excludedInput.trim()]);
                        setExcludedInput("");
                      }
                    }}
                  >
                    Exclude
                  </Button>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {excludedTopics.map((ex) => (
                    <span
                      key={ex}
                      onClick={() => setExcludedTopics(excludedTopics.filter((x) => x !== ex))}
                      className="cursor-pointer rounded-full bg-red-500/10 text-red-600 px-2.5 py-0.5 text-xs"
                    >
                      {ex} &times;
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="ghost" onClick={() => navigate("/")}>
                Skip for now
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save & Open MyNews Feed"}
              </Button>
            </div>
          </form>
        </Card>
      </main>
    </div>
  );
}
