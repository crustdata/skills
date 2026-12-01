// CompanyAutocomplete.tsx: a company field with a logo dropdown. React 18+, no dependencies.
// It calls your own backend route (/api/companies?q=...), which runs suggest.mjs with your API key.
//
//   <CompanyAutocomplete onSelect={(c) => setCompany(c)} />
import { useEffect, useRef, useState } from "react";

type Company = { name: string; domain: string; logo: string; headcount: number | null };

export function CompanyAutocomplete({ onSelect }: { onSelect: (c: Company) => void }) {
  const [text, setText] = useState("");
  const [items, setItems] = useState<Company[]>([]);
  const [active, setActive] = useState(0);
  const [open, setOpen] = useState(false);
  const picked = useRef("");

  useEffect(() => {
    const q = text.trim();
    if (q.length < 2 || q === picked.current) {
      setItems([]);
      return;
    }
    const ctrl = new AbortController();
    const t = setTimeout(async () => {
      try {
        const r = await fetch(`/api/companies?q=${encodeURIComponent(q)}`, { signal: ctrl.signal });
        setItems(r.ok ? await r.json() : []);
        setActive(0);
        setOpen(true);
      } catch {
        /* aborted by the next keystroke, or offline: keep the plain text */
      }
    }, 250); // debounce: one request per pause in typing, not per key
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [text]);

  const choose = (c: Company) => {
    picked.current = c.name;
    setText(c.name);
    setOpen(false);
    onSelect(c);
  };

  return (
    <div style={{ position: "relative", width: 420 }}>
      <input
        value={text}
        placeholder="Company"
        role="combobox"
        aria-expanded={open && items.length > 0}
        aria-autocomplete="list"
        onChange={(e) => setText(e.target.value)}
        onBlur={() => setTimeout(() => setOpen(false), 100)}
        onKeyDown={(e) => {
          if (!open || !items.length) return;
          if (e.key === "ArrowDown") setActive((i) => (i + 1) % items.length);
          else if (e.key === "ArrowUp") setActive((i) => (i - 1 + items.length) % items.length);
          else if (e.key === "Enter") choose(items[active]);
          else if (e.key === "Escape") setOpen(false);
          else return;
          e.preventDefault();
        }}
        style={{ width: "100%", padding: "10px 12px", fontSize: 16, border: "1px solid #d4d4d8", borderRadius: 8 }}
      />
      {open && items.length > 0 && (
        <ul role="listbox" style={{ position: "absolute", top: "100%", left: 0, right: 0, margin: "4px 0 0", padding: 4, listStyle: "none", background: "#fff", border: "1px solid #e4e4e7", borderRadius: 10, boxShadow: "0 8px 24px rgba(0,0,0,.08)", zIndex: 10 }}>
          {items.map((c, i) => (
            <li
              key={c.domain}
              role="option"
              aria-selected={i === active}
              onMouseDown={() => choose(c)}
              onMouseEnter={() => setActive(i)}
              style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 8, cursor: "pointer", background: i === active ? "#f1effd" : "transparent" }}
            >
              <img src={c.logo} alt="" width={28} height={28} style={{ borderRadius: 6, objectFit: "cover" }} />
              <span style={{ flex: 1 }}>
                <span style={{ display: "block", fontWeight: 500 }}>{c.name}</span>
                <span style={{ display: "block", fontSize: 13, color: "#71717a" }}>{c.domain}</span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
