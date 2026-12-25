import React, { useState, useEffect } from "react";
import { fetchCmsTab, isActive } from "@/lib/cms-client";

function isDark() {
  return document.documentElement.classList.contains("dark");
}

function formatDate(dateStr) {
  if (!dateStr) return "";
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return String(dateStr);
    const dd = String(d.getDate()).padStart(2, "0");
    const mm = String(d.getMonth() + 1).padStart(2, "0");
    const yyyy = d.getFullYear();
    return `${dd}-${mm}-${yyyy}`;
  } catch {
    return String(dateStr);
  }
}

function MarqueeItem({ item, dark }) {
  const navy = dark ? "hsl(222 20% 85%)" : "hsl(222 47% 20%)";
  const navyMuted = dark ? "hsl(222 20% 70%)" : "hsl(222 47% 20% / 0.7)";
  const badgeBg = dark ? "hsl(222 20% 25%)" : "hsl(222 47% 20%)";
  const badgeFg = dark ? "hsl(45 93% 58%)" : "hsl(var(--gold))";

  const Tag = item.link ? "a" : "span";
  const linkProps = item.link
    ? { href: item.link, target: "_blank", rel: "noopener noreferrer" }
    : {};

  return (
    <Tag
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
        whiteSpace: "nowrap",
        flexShrink: 0,
        textDecoration: "none",
        cursor: item.link ? "pointer" : "default",
        borderRadius: "6px",
        padding: "2px 4px",
        transition: "background 0.15s",
      }}
      onMouseEnter={(e) => {
        if (item.link) e.currentTarget.style.background = dark ? "hsl(142 40% 25%)" : "hsl(45 93% 75%)";
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.background = "transparent";
      }}
      {...linkProps}
    >
      <span
        style={{
          borderRadius: "9999px",
          background: badgeBg,
          color: badgeFg,
          padding: "3px 12px",
          fontSize: "12px",
          fontWeight: 700,
          textTransform: "uppercase",
          letterSpacing: "0.05em",
          lineHeight: 1.6,
        }}
      >
        {item.category}
      </span>
      <span
        style={{
          fontWeight: 600,
          fontSize: "15px",
          lineHeight: 1,
          color: navy,
        }}
      >
        {item.title}
      </span>
      <span
        style={{
          fontSize: "14px",
          color: navyMuted,
        }}
      >
        {item.body}
      </span>
      {item.date && (
        <span
          style={{
            fontSize: "11px",
            fontWeight: 600,
            color: navyMuted,
            marginLeft: "0.5rem",
            whiteSpace: "nowrap",
          }}
        >
          • {formatDate(item.date)}
        </span>
      )}
      {item.link && (
        <span
          style={{
            fontSize: "12px",
            fontWeight: 600,
            color: dark ? "hsl(45 93% 58%)" : "hsl(var(--gold))",
            marginLeft: "0.25rem",
            whiteSpace: "nowrap",
          }}
        >
          Register →
        </span>
      )}
    </Tag>
  );
}

export default function AnnouncementMarquee() {
  const [items, setItems] = useState([]);
  const [darkMode, setDarkMode] = useState(isDark());

  useEffect(() => {
    let cancelled = false;
    fetchCmsTab("Announcements").then((rows) => {
      if (cancelled) return;
      const parsed = rows
        .filter((r) => isActive(r))
        .map((r, i) => ({
          id: r.Id || `cms-${i}`,
          title: r.Title || "",
          body: r.Content || "",
          category: r.Category || "Announcement",
          link: r.URL || "",
          date: r.Date || "",
        }))
        .filter((item) => item.title.trim() !== "");
      setItems(parsed);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const observer = new MutationObserver(() => setDarkMode(isDark()));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => observer.disconnect();
  }, []);

  if (items.length === 0) return null;

  const duration = Math.max(items.length * 12, 40);
  const bgColor = darkMode ? "hsl(142 40% 18%)" : "hsl(45 93% 85%)";
  const height = darkMode ? "40px" : "38px";

  return (
    <>
      <style>{`@keyframes marquee-rtl{from{transform:translateX(0)}to{transform:translateX(-50%)}}`}</style>
      <div
        style={{
          background: bgColor,
          overflow: "hidden",
          height,
        }}
      >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          height: "100%",
          width: "max-content",
          animation: `marquee-rtl ${duration}s linear infinite`,
          willChange: "transform",
          maskImage:
            "linear-gradient(to right, transparent, black 2.5%, black 97.5%, transparent)",
          WebkitMaskImage:
            "linear-gradient(to right, transparent, black 2.5%, black 97.5%, transparent)",
        }}
        onMouseEnter={(e) =>
          (e.currentTarget.style.animationPlayState = "paused")
        }
        onMouseLeave={(e) =>
          (e.currentTarget.style.animationPlayState = "running")
        }
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            height: "100%",
            gap: "1.5rem",
            paddingRight: "1.5rem",
          }}
        >
          {items.map((item) => (
            <MarqueeItem key={item.id} item={item} dark={darkMode} />
          ))}
        </div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            height: "100%",
            gap: "1.5rem",
            paddingRight: "1.5rem",
          }}
          aria-hidden="true"
        >
          {items.map((item) => (
            <MarqueeItem key={`${item.id}-copy`} item={item} dark={darkMode} />
          ))}
        </div>
      </div>
      </div>
    </>
  );
}
