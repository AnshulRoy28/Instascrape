"use client";

import { useState, useEffect } from "react";
import * as XLSX from "xlsx";

interface Summary {
  category: string;
  summary: string;
  created_at: string;
}

interface Post {
  id: number;
  company_name: string;
  source: string;
  post_url: string;
  caption: string;
  posted_at: string;
  collected_at: string;
  summary: Summary | null;
}

interface Company {
  name: string;
  instagram: string;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Dashboard() {
  const [posts, setPosts] = useState<Post[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [loading, setLoading] = useState(true);
  const [scraping, setScraping] = useState(false);
  const [filter, setFilter] = useState("all");
  const [toast, setToast] = useState<{ show: boolean; message: string }>({ show: false, message: "" });

  // Add company form state
  const [newCompanyName, setNewCompanyName] = useState("");
  const [newInstagramHandle, setNewInstagramHandle] = useState("");
  const [addingCompany, setAddingCompany] = useState(false);

  // Fetch companies list on mount
  const fetchCompanies = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/companies`);
      if (!res.ok) throw new Error("Failed to fetch companies");
      const data = await res.json();
      setCompanies(data);
    } catch (err) {
      console.error("Error fetching companies:", err);
    }
  };

  useEffect(() => {
    fetchCompanies();
  }, []);

  // Fetch posts from backend
  const fetchPosts = async (companyFilter: string) => {
    setLoading(true);
    try {
      let url = `${API_BASE_URL}/posts`;
      if (companyFilter !== "all") {
        url += `?company=${companyFilter}`;
      }
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to fetch posts");
      const data = await res.json();
      setPosts(data);
    } catch (err) {
      console.error("Error fetching posts:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPosts(filter);
  }, [filter]);

  // Handle manual scrape request
  const handleScrape = async () => {
    setScraping(true);
    try {
      let url = `${API_BASE_URL}/scrape`;
      if (filter !== "all") {
        url += `?company=${filter}`;
      }
      const res = await fetch(url, { method: "POST" });
      if (!res.ok) throw new Error("Scraping request failed");
      const result = await res.json();
      
      // Show success toast
      showToast(result.message || "Scraping completed!");
      
      // Refresh posts list
      fetchPosts(filter);
    } catch (err) {
      console.error("Error triggering scrape:", err);
      showToast("Failed to run scraper. Make sure browser is installed and cookies are valid.");
    } finally {
      setScraping(false);
    }
  };

  // Handle adding a new company persistently and scraping it immediately
  const handleAddCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCompanyName.trim() || !newInstagramHandle.trim()) {
      showToast("Please fill in both fields.");
      return;
    }

    // Clean Instagram Handle (remove leading @ or url prefixes)
    let handle = newInstagramHandle.trim();
    if (handle.startsWith("@")) {
      handle = handle.substring(1);
    }
    if (handle.includes("instagram.com/")) {
      handle = handle.split("instagram.com/")[1].split("/")[0].split("?")[0];
    }
    handle = handle.replace("/", "").split("?")[0].trim();

    if (!handle) {
      showToast("Invalid Instagram handle.");
      return;
    }

    setAddingCompany(true);
    setScraping(true);
    showToast(`Adding ${newCompanyName}...`);

    try {
      // 1. POST to /companies to save persistently
      const res = await fetch(`${API_BASE_URL}/companies`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: newCompanyName.trim(), instagram: handle })
      });
      if (!res.ok) throw new Error("Failed to add company configuration");
      const result = await res.json();
      
      if (result.companies) {
        setCompanies(result.companies);
      }

      if (result.status === "exists") {
        showToast("Startup already exists. Scraping latest content...");
      } else {
        showToast(`${newCompanyName} added! Starting live scrape...`);
      }

      // 2. POST to /scrape?company=... to scrape just this company
      const scrapeRes = await fetch(`${API_BASE_URL}/scrape?company=${handle}`, {
        method: "POST"
      });
      
      if (!scrapeRes.ok) throw new Error("Scraping new company failed");
      const scrapeResult = await scrapeRes.json();
      
      showToast(scrapeResult.message || `Scraped ${newCompanyName} successfully!`);
      
      // 3. Clear inputs, switch filter tab to the new company, and refresh feed!
      setNewCompanyName("");
      setNewInstagramHandle("");
      const companySlug = newCompanyName.toLowerCase().replace(/\s+/g, "-");
      setFilter(companySlug);
      fetchPosts(companySlug);

    } catch (err) {
      console.error("Error adding and scraping company:", err);
      showToast("Error adding/scraping company. Verify cookies and API connectivity.");
    } finally {
      setAddingCompany(false);
      setScraping(false);
    }
  };

  // Convert current posts list to an Excel sheet (.xlsx) and trigger download
  const handleExportExcel = () => {
    if (posts.length === 0) {
      showToast("No posts to export.");
      return;
    }

    // Map posts to rows of data
    const data = posts.map(post => ({
      "Company Name": post.company_name,
      "Source": post.source,
      "Post URL": post.post_url,
      "Posted Date": formatDate(post.posted_at),
      "Category": post.summary?.category || "General Update",
      "AI Summary": post.summary?.summary || "",
      "Original Caption": post.caption || ""
    }));

    // Create a worksheet from the JSON data
    const worksheet = XLSX.utils.json_to_sheet(data);
    
    // Create a new workbook and append the worksheet
    const workbook = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(workbook, worksheet, "Startup Activities");

    // Set dynamic column widths for readability
    const maxLens = [18, 12, 35, 20, 18, 55, 60];
    worksheet["!cols"] = maxLens.map(len => ({ wch: len }));

    // Generate Excel file and trigger save
    XLSX.writeFile(workbook, `startup_activities_${filter}_export.xlsx`);
    
    showToast("Exported to Excel successfully!");
  };

  const showToast = (message: string) => {
    setToast({ show: true, message });
    setTimeout(() => {
      setToast({ show: false, message: "" });
    }, 4000);
  };

  // Helper to get category badge css class
  const getCategoryBadgeClass = (category: string | undefined) => {
    if (!category) return "badge badge-general";
    switch (category) {
      case "Product Launch": return "badge badge-launch";
      case "Marketing Campaign": return "badge badge-campaign";
      case "Collaboration": return "badge badge-collab";
      case "Event": return "badge badge-event";
      case "Hiring": return "badge badge-hiring";
      default: return "badge badge-general";
    }
  };

  // Helper to format timestamps
  const formatDate = (dateStr: string) => {
    if (!dateStr) return "Unknown";
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  };

  // Calculate statistics
  const totalPosts = posts.length;
  
  const getLatestActivity = () => {
    if (posts.length === 0) return "Never";
    const sorted = [...posts].sort((a, b) => new Date(b.posted_at).getTime() - new Date(a.posted_at).getTime());
    return formatDate(sorted[0].posted_at);
  };

  // Contextual Scrape button label
  const getScrapeButtonLabel = () => {
    if (filter === "all") return "Trigger Scraping";
    const activeCompany = companies.find(c => c.name.toLowerCase().replace(/\s+/g, "-") === filter);
    return activeCompany ? `Scrape ${activeCompany.name} Only` : "Trigger Scraping";
  };

  return (
    <div className="app-container">
      {/* Toast Notification */}
      {toast.show && (
        <div className="toast">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          <span>{toast.message}</span>
        </div>
      )}

      {/* Header */}
      <header className="app-header">
        <div className="logo-group">
          <h1 className="logo-title">Startup Activity Tracker</h1>
          <p className="logo-subtitle">Real-time competitive intelligence from social media</p>
        </div>
        <div className="actions-group">
          <button 
            className="btn btn-secondary"
            onClick={handleExportExcel}
            disabled={posts.length === 0}
          >
            <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
            </svg>
            Export to Excel
          </button>
          <button 
            className="btn btn-primary" 
            onClick={handleScrape} 
            disabled={scraping}
          >
            {scraping ? (
              <>
                <span className="spinner" style={{ width: "16px", height: "16px", borderWidth: "2px", borderTopColor: "#fff" }}></span>
                Scraping Instagram...
              </>
            ) : (
              <>
                <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99" />
                </svg>
                {getScrapeButtonLabel()}
              </>
            )}
          </button>
        </div>
      </header>

      {/* Statistics / Overview */}
      <section className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Monitored Startups</span>
          <span className="stat-value">{companies.length || 2}</span>
          <span className="stat-desc">
            {companies.map(c => c.name).join(", ") || "Senses, Go Zero"}
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Collected Posts</span>
          <span className="stat-value">{totalPosts}</span>
          <span className="stat-desc">All historical matches</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Posts Breakdown</span>
          <span className="stat-value" style={{ fontSize: "1.1rem", marginTop: "0.5rem", fontWeight: 600 }}>
            {companies.length > 0 
              ? companies.map(c => {
                  const count = posts.filter(p => p.company_name.toLowerCase().includes(c.name.toLowerCase())).length;
                  return `${c.name}: ${count}`;
                }).join(" | ")
              : "No active companies"}
          </span>
          <span className="stat-desc">Count of posts currently loaded</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Latest Activity Detected</span>
          <span className="stat-value" style={{ fontSize: "1.15rem", marginTop: "0.5rem", fontWeight: 600 }}>
            {getLatestActivity()}
          </span>
          <span className="stat-desc">Most recent Instagram post date</span>
        </div>
      </section>

      {/* Add Company Panel Form */}
      <section className="form-panel">
        <div className="form-title-group">
          <h2 className="form-title">Add Startup to Tracker</h2>
          <p className="form-subtitle">Track and analyze a new startup's Instagram page instantly without scraping other accounts</p>
        </div>
        <form onSubmit={handleAddCompany} className="form-inputs-group">
          <div className="form-field">
            <label className="form-label">Company Name</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Third Wave Coffee"
              value={newCompanyName}
              onChange={(e) => setNewCompanyName(e.target.value)}
              disabled={addingCompany}
              required
            />
          </div>
          <div className="form-field">
            <label className="form-label">Instagram Username / Profile URL</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. thirdwavecoffeeroasters"
              value={newInstagramHandle}
              onChange={(e) => setNewInstagramHandle(e.target.value)}
              disabled={addingCompany}
              required
            />
          </div>
          <button 
            type="submit" 
            className="btn btn-primary form-submit-btn"
            disabled={addingCompany}
          >
            {addingCompany ? (
              <>
                <span className="spinner" style={{ width: "16px", height: "16px", borderWidth: "2px", borderTopColor: "#fff", marginRight: "6px" }}></span>
                Adding & Scraping...
              </>
            ) : (
              "Add & Scrape Startup"
            )}
          </button>
        </form>
      </section>

      {/* Filters & Controls */}
      <section className="filter-section">
        <div className="filter-group">
          <button 
            className={`filter-btn ${filter === "all" ? "active" : ""}`}
            onClick={() => setFilter("all")}
          >
            All Startups
          </button>
          {companies.map((comp) => {
            const slug = comp.name.toLowerCase().replace(/\s+/g, "-");
            return (
              <button 
                key={comp.instagram}
                className={`filter-btn ${filter === slug ? "active" : ""}`}
                onClick={() => setFilter(slug)}
              >
                {comp.name}
              </button>
            );
          })}
        </div>
        <div className="feed-title-count">
          Showing <span>{totalPosts}</span> updates
        </div>
      </section>

      {/* Feed Area */}
      {loading ? (
        <div className="loading-container">
          <div className="spinner"></div>
          <p style={{ color: "var(--text-secondary)" }}>Loading startup activities...</p>
        </div>
      ) : posts.length === 0 ? (
        <div className="empty-container">
          <svg width="48" height="48" fill="none" stroke="var(--text-muted)" strokeWidth="1.5" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          <h2 className="empty-title">No posts found</h2>
          <p className="empty-desc">
            No Instagram activities have been collected for this startup yet. Click "Trigger Scraping" at the top right to start fetching updates!
          </p>
          <button className="btn btn-primary" onClick={handleScrape} disabled={scraping}>
            Trigger Initial Scrape
          </button>
        </div>
      ) : (
        <div className="feed-grid">
          {posts.map((post) => {
            const companySlug = post.company_name.toLowerCase().includes("senses") 
              ? "senses" 
              : post.company_name.toLowerCase().includes("zero") 
                ? "go-zero" 
                : "other-startup";
            
            return (
              <article key={post.id} className={`post-card ${companySlug}`}>
                <div className="card-header">
                  <div className="company-info">
                    <h3 className="company-name">{post.company_name}</h3>
                    <span className="post-source">
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.051.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z" />
                      </svg>
                      {post.source}
                    </span>
                  </div>
                  <span className={getCategoryBadgeClass(post.summary?.category)}>
                    {post.summary?.category || "General Update"}
                  </span>
                </div>

                <div className="card-content">
                  <span className="summary-label">AI Summary</span>
                  <p className="summary-text">
                    {post.summary?.summary || "Analyzing update..."}
                  </p>
                  
                  {post.caption && (
                    <>
                      <span className="summary-label" style={{ marginTop: "0.5rem" }}>Original Caption</span>
                      <p className="original-caption">{post.caption}</p>
                    </>
                  )}
                </div>

                <div className="card-footer">
                  <span className="post-date">Posted {formatDate(post.posted_at)}</span>
                  <a 
                    href={post.post_url} 
                    target="_blank" 
                    rel="noopener noreferrer" 
                    className="instagram-link"
                  >
                    View Post
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 6H5.25A2.25 2.25 0 003 8.25v10.5A2.25 2.25 0 005.25 21h10.5A2.25 2.25 0 0018 18.75V10.5m-10.5 6L21 3m0 0h-5.25M21 3v5.25" />
                    </svg>
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
