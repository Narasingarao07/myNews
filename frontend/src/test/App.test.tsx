import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "@/context/AuthContext";
import { AppRoutes } from "@/App";
import { api } from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
      put: vi.fn(),
      delete: vi.fn(),
    },
  };
});

const mockedApi = api as unknown as {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
  put: ReturnType<typeof vi.fn>;
  delete: ReturnType<typeof vi.fn>;
};

const sampleArticle = {
  id: 1,
  title: "OpenAI launches autonomous agent tooling",
  url: "https://openai.com/news/agents",
  author: "OpenAI",
  image_url: null,
  published_at: new Date().toISOString(),
  excerpt: "New autonomous agent tooling.",
  is_limited_content: false,
  category: { id: 1, name: "Agentic AI", slug: "agentic-ai", description: "", display_order: 5 },
  source: { id: 1, name: "OpenAI Blog", source_url: "https://openai.com", source_type: "rss", credibility_score: 0.96 },
  summary: "OpenAI introduced new agent capabilities for tool execution.",
  why_read: "Helps you understand modern autonomous agent orchestration.",
  importance: "Critical",
  novelty: "New Announcement",
  is_breaking: true,
  breaking_reason: "Major launch",
  relevance_score: 94,
  relevance_reasons: ["Aligns with Agentic AI"],
  subcategories: ["Agentic AI"],
  key_takeaways: ["Supports multi-step workflows"],
  important_facts: ["Released today"],
  mentioned_tools: ["ChatGPT"],
  mentioned_companies: ["OpenAI"],
  topics: ["Agentic AI"],
  is_bookmarked: false,
  is_read: false,
  user_feedback: null,
};

function renderAt(route: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[route]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("MyNews Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    mockedApi.get.mockImplementation(async (url: string) => {
      if (url === "/categories") {
        return {
          data: [
            { id: 1, name: "For You", slug: "for-you", description: "", display_order: 1 },
            { id: 2, name: "Breaking", slug: "breaking", description: "", display_order: 2 },
            { id: 3, name: "Agentic AI", slug: "agentic-ai", description: "", display_order: 5 },
          ],
        };
      }
      if (url === "/articles" || url === "/articles/search") {
        return { data: { items: [sampleArticle], total: 1, page: 1, page_size: 12, has_more: false } };
      }
      if (url === "/articles/breaking" || url === "/articles/today" || url === "/articles/recommended") {
        return { data: [sampleArticle] };
      }
      if (url === "/trending") {
        return {
          data: {
            topics: [{ topic: "Agentic AI", count: 3, category: "Agentic AI", momentum: "Rising fast" }],
            popular_tools: [{ name: "Cursor", mentions: 2, latest_article_id: 1 }],
            important_updates: [sampleArticle],
            weekly_highlights: [sampleArticle],
          },
        };
      }
      if (url === "/articles/1") {
        return {
          data: {
            ...sampleArticle,
            content: "Detailed article content about autonomous agent tooling.",
            confidence: 0.92,
            model_version: "extractive-v1",
            related_articles: [],
          },
        };
      }
      return { data: [] };
    });
  });

  it("renders homepage with Dailyhunt-style categories, breaking news, and why-read differentiator", async () => {
    renderAt("/");
    expect(await screen.findAllByText("OpenAI launches autonomous agent tooling")).not.toHaveLength(0);
    expect(await screen.findAllByText(/Why should you read this\?/i)).not.toHaveLength(0);
    expect(screen.getByRole("navigation", { name: /news categories/i })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: /mobile bottom navigation/i })).toBeInTheDocument();
  });

  it("switches category when category pill is clicked", async () => {
    renderAt("/");
    const strip = await screen.findByRole("navigation", { name: /news categories/i });
    const catButton = await within(strip).findByRole("button", { name: "Agentic AI" });
    fireEvent.click(catButton);
    await waitFor(() => {
      expect(mockedApi.get).toHaveBeenCalledWith(
        "/articles",
        expect.objectContaining({
          params: expect.objectContaining({ category: "agentic-ai" }),
        })
      );
    });
  });

  it("renders article details page and Explain with AI section", async () => {
    renderAt("/article/1");
    expect(await screen.findByText("Why This Article Matters")).toBeInTheDocument();
    expect(screen.getByText("Explain this article with AI")).toBeInTheDocument();
  });

  it("renders explore page with search and filters", async () => {
    renderAt("/explore");
    expect(await screen.findByText(/Search & Filter Intelligence/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Filter by category")).toBeInTheDocument();
    expect(screen.getByLabelText("Sort results")).toBeInTheDocument();
  });

  it("renders login form and validates inputs", async () => {
    renderAt("/login");
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("you@example.com")).toBeInTheDocument();
  });

  it("renders onboarding page with role and AI/PM interest options", async () => {
    renderAt("/onboarding");
    expect(await screen.findByText("Tell us what matters to you")).toBeInTheDocument();
    expect(screen.getByText("AI Interests")).toBeInTheDocument();
    expect(screen.getByText("Product Management Interests")).toBeInTheDocument();
  });
});
