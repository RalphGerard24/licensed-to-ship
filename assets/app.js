(() => {
  "use strict";
  const root = document.documentElement;
  root.classList.add("js");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const easeOut = (t) => 1 - Math.pow(1 - t, 4);

  /* ---------- one-time reveal of margin notes, with count-up stats ---------- */
  function countUp(el) {
    const target = parseFloat(el.dataset.count);
    if (!isFinite(target) || reduce) return;
    const decimals = (el.dataset.count.split(".")[1] || "").length;
    const fmt = (v) => v.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    const t0 = performance.now(), dur = 1100;
    const tick = (now) => {
      const p = Math.min(1, (now - t0) / dur);
      el.textContent = fmt(target * easeOut(p));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  const reveals = $$("[data-reveal]");
  if ("IntersectionObserver" in window && !reduce) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        const el = e.target;
        // stagger siblings that enter together
        const idx = Array.from(el.parentElement.children).indexOf(el);
        el.style.transitionDelay = `${Math.min(idx, 3) * 70}ms`;
        el.classList.add("is-in");
        $$("[data-count]", el).forEach(countUp);
        io.unobserve(el);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.15 });
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("is-in"));
  }

  /* ---------- chapter covers: draw once in view, pause the orbit off screen ---------- */
  const covers = $$(".cover");
  if ("IntersectionObserver" in window && !reduce) {
    const co = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        const c = e.target;
        if (e.isIntersecting && !c.classList.contains("is-live")) {
          requestAnimationFrame(() => c.classList.add("is-live"));
          $$("[data-count]", c).forEach(countUp);
        }
        c.classList.toggle("is-paused", !e.isIntersecting);
      });
    }, { threshold: 0.35 });
    covers.forEach((c) => co.observe(c));
  } else {
    covers.forEach((c) => c.classList.add("is-live"));
  }

  /* ---------- pointer light on glass (decorative, fine pointers only) ---------- */
  if (finePointer) {
    document.addEventListener("pointermove", (e) => {
      const card = e.target.closest(".note, .pager");
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - r.left}px`);
      card.style.setProperty("--my", `${e.clientY - r.top}px`);
    }, { passive: true });
  }

  /* ---------- citation popover ---------- */
  const pop = $(".cite-pop");
  let openChip = null, hoverTimer = 0, closeTimer = 0, warm = false, warmTimer = 0;
  const arrow = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>';

  function place(chip) {
    const r = chip.getBoundingClientRect();
    const w = pop.offsetWidth, h = pop.offsetHeight;
    const vw = document.documentElement.clientWidth;
    let left = r.left + r.width / 2 - w / 2;
    left = Math.max(16, Math.min(left, vw - w - 16));
    const below = r.bottom + 10 + h < window.innerHeight || r.top < h + 20;
    const top = below ? r.bottom + 10 : r.top - h - 10;
    const ox = r.left + r.width / 2 - left;
    pop.style.left = `${left + scrollX}px`;
    pop.style.top = `${top + scrollY}px`;
    pop.style.setProperty("--origin", `${ox}px ${below ? "0" : "100%"}`);
  }
  function openPop(chip, instant) {
    const ref = window.REFS && window.REFS[chip.dataset.ref];
    if (!ref) return;
    clearTimeout(closeTimer);
    if (openChip && openChip !== chip) openChip.setAttribute("aria-expanded", "false");
    openChip = chip;
    chip.setAttribute("aria-expanded", "true");
    pop.innerHTML = "";
    const p = document.createElement("p");
    p.textContent = ref.text;
    const links = document.createElement("p");
    links.className = "pop-links";
    links.innerHTML = `<a href="${ref.url}" target="_blank" rel="noopener">Open source ${arrow}</a>` +
      `<a class="ghost" href="${chip.getAttribute("href")}">All references</a>`;
    pop.append(p, links);
    pop.hidden = false;
    pop.classList.toggle("instant", !!instant);
    pop.dataset.state = "closed";
    place(chip);
    requestAnimationFrame(() => { pop.dataset.state = "open"; });
    warm = true; clearTimeout(warmTimer);
  }
  function closePop() {
    if (!openChip) return;
    openChip.setAttribute("aria-expanded", "false");
    openChip = null;
    pop.classList.remove("instant");
    pop.dataset.state = "closed";
    warmTimer = setTimeout(() => { warm = false; }, 400);
  }
  if (pop) {
    $$(".cite[data-ref]").forEach((c) => { c.setAttribute("aria-expanded", "false"); c.setAttribute("aria-haspopup", "dialog"); });
    pop.addEventListener("transitionend", () => { if (pop.dataset.state === "closed") pop.hidden = true; });

    if (finePointer) {
      document.addEventListener("pointerover", (e) => {
        const chip = e.target.closest(".cite[data-ref]");
        if (chip) {
          clearTimeout(hoverTimer); clearTimeout(closeTimer);
          if (chip === openChip) return;
          // first tooltip waits; once one is open, neighbours open instantly
          hoverTimer = setTimeout(() => openPop(chip, warm), warm ? 0 : 280);
        } else if (e.target.closest(".cite-pop")) {
          clearTimeout(closeTimer);
        }
      });
      document.addEventListener("pointerout", (e) => {
        const from = e.target.closest(".cite[data-ref], .cite-pop");
        if (!from) return;
        const to = e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".cite[data-ref], .cite-pop");
        if (to) return;
        clearTimeout(hoverTimer);
        closeTimer = setTimeout(closePop, 180);
      });
    }
    // Touch: first tap shows the source, second tap follows the link.
    document.addEventListener("click", (e) => {
      const chip = e.target.closest(".cite[data-ref]");
      if (chip) {
        if (chip !== openChip) { e.preventDefault(); openPop(chip, false); }
        return;
      }
      if (!e.target.closest(".cite-pop")) closePop();
    });
    document.addEventListener("focusin", (e) => {
      const chip = e.target.closest(".cite[data-ref]");
      if (chip && chip.matches(":focus-visible")) openPop(chip, warm);
      else if (!e.target.closest(".cite-pop")) closePop();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && openChip) { const c = openChip; closePop(); c.focus(); }
    });
    addEventListener("resize", () => openChip && place(openChip), { passive: true });
  }

  /* ---------- penalty selector (RA 8293 Sec. 217) ---------- */
  $$("[data-penalty]").forEach((box) => {
    const table = $$("table").find((t) => /First offense/.test(t.textContent));
    const rows = table ? $$("tbody tr", table) : [];
    const data = rows.length ? rows.map((r) => $$("td", r).slice(1).map((td) => td.textContent.trim())) : [
      ["1 year to 3 years", "₱50,000 to ₱150,000"],
      ["3 years and 1 day to 6 years", "₱150,000 to ₱500,000"],
      ["6 years and 1 day to 9 years", "₱500,000 to ₱1,500,000"],
    ];
    const out = $(".penalty-out", box);
    const seg = $(".seg", box);
    const btns = $$("button", seg);
    const select = (i, fromUser) => {
      btns.forEach((b, j) => { b.setAttribute("aria-checked", String(i === j)); b.tabIndex = i === j ? 0 : -1; });
      seg.style.setProperty("--seg", i);
      box.style.setProperty("--seg", i);
      rows.forEach((r, j) => r.classList.toggle("is-lit", fromUser && i === j));
      if (!fromUser) return;
      out.classList.add("swap");
      setTimeout(() => {
        $$("dd", out).forEach((dd, k) => { dd.textContent = data[i][k]; });
        out.classList.remove("swap");
      }, reduce ? 0 : 140);
    };
    btns.forEach((b, i) => {
      b.addEventListener("click", () => select(i, true));
      b.addEventListener("keydown", (e) => {
        const d = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
        if (!d) return;
        e.preventDefault();
        const n = (i + d + btns.length) % btns.length;
        btns[n].focus(); select(n, true);
      });
    });
    select(0, false);
  });

  /* ---------- article: scroll-spy rail, progress, mobile sheet ---------- */
  const article = $(".article");
  if (article) {
    const rail = $(".rail", article);
    const links = $$("a[data-spy]", rail);
    const thumb = $(".rail-thumb", rail);
    const mBtn = $(".mobile-bar-btn");
    const mLabel = $(".mobile-bar-label");
    const mProg = $(".mobile-progress");
    const bar = $(".read-progress");
    const sections = links.map((a) => document.getElementById(a.dataset.spy)).filter(Boolean);
    const body = $(".article-body");
    let current = null;

    const setCurrent = (id) => {
      if (id === current) return;
      current = id;
      links.forEach((a) => a.setAttribute("aria-current", String(a.dataset.spy === id)));
      const a = links.find((l) => l.dataset.spy === id);
      if (a && thumb) {
        const olTop = a.closest("ol").offsetTop;
        thumb.style.transform = `translateY(${olTop + a.parentElement.offsetTop + 4}px)`;
        thumb.style.height = `${a.offsetHeight - 8}px`;
        thumb.style.opacity = "1";
        // keep the active entry visible inside a long rail
        const rr = rail.getBoundingClientRect(), ar = a.getBoundingClientRect();
        if (getComputedStyle(rail).position === "sticky" && (ar.bottom > rr.bottom - 24 || ar.top < rr.top + 24)) {
          rail.scrollTo({ top: a.parentElement.offsetTop - rail.clientHeight / 2, behavior: reduce ? "auto" : "smooth" });
        }
      }
      if (a && mLabel) {
        const num = a.querySelector(".rail-num").textContent.trim();
        mLabel.textContent = `${num ? num + "  " : ""}${a.querySelector(".rail-text").textContent}`;
      }
      try {
        localStorage.setItem("spic:last", JSON.stringify({ chapter: article.dataset.chapter, id, label: a ? a.querySelector(".rail-text").textContent : "" }));
      } catch (_) { /* storage unavailable */ }
    };

    let ticking = false;
    const onScroll = () => {
      ticking = false;
      const line = innerHeight * 0.3;
      let active = sections[0];
      for (const s of sections) { if (s.getBoundingClientRect().top - line <= 0) active = s; else break; }
      if (active) setCurrent(active.id);
      const br = body.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, (innerHeight * 0.5 - br.top) / br.height));
      if (bar) bar.style.setProperty("--p", p.toFixed(4));
      if (mProg) mProg.style.setProperty("--p", p.toFixed(3));
    };
    addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
    addEventListener("resize", () => { current = null; onScroll(); }, { passive: true });
    onScroll();

    // mobile: the rail becomes a sheet under the sticky section bar
    if (mBtn) {
      const close = () => { rail.classList.remove("open"); mBtn.setAttribute("aria-expanded", "false"); };
      mBtn.addEventListener("click", () => {
        const open = !rail.classList.contains("open");
        rail.classList.toggle("open", open);
        mBtn.setAttribute("aria-expanded", String(open));
        if (open) { const a = links.find((l) => l.dataset.spy === current); a && a.scrollIntoView({ block: "center" }); }
      });
      links.forEach((a) => a.addEventListener("click", close));
      document.addEventListener("click", (e) => { if (!e.target.closest(".rail, .mobile-bar")) close(); });
      document.addEventListener("keydown", (e) => { if (e.key === "Escape" && rail.classList.contains("open")) { close(); mBtn.focus(); } });
    }
  }


  /* =================== campaign =================== */
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (_) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) { /* storage unavailable */ } },
  };

  // floating hero widgets drift with the pointer, eased like a spring
  const widgets = $$(".fw");
  if (widgets.length && finePointer && !reduce) {
    let tx = 0, ty = 0, x = 0, y = 0, raf = 0;
    const step = () => {
      x += (tx - x) * 0.08; y += (ty - y) * 0.08;
      widgets.forEach((w) => { const d = +w.dataset.depth; w.style.transform = `translate3d(${x * d}px, ${y * d}px, 0)`; });
      raf = Math.abs(tx - x) + Math.abs(ty - y) > 0.001 ? requestAnimationFrame(step) : 0;
    };
    $(".hero").addEventListener("pointermove", (e) => {
      tx = e.clientX / innerWidth - 0.5; ty = e.clientY / innerHeight - 0.5;
      if (!raf) raf = requestAnimationFrame(step);
    }, { passive: true });
  }

  // three shortcuts: flip to the violation
  $$(".flip-btn").forEach((b) => b.addEventListener("click", () => b.setAttribute("aria-pressed", String(b.getAttribute("aria-pressed") !== "true"))));

  // myths: one open at a time
  const mythBtns = $$(".myth-q");
  mythBtns.forEach((b) => b.addEventListener("click", () => {
    const open = b.getAttribute("aria-expanded") !== "true";
    mythBtns.forEach((o) => o.setAttribute("aria-expanded", "false"));
    b.setAttribute("aria-expanded", String(open));
  }));

  // who pays: tabs with a blurred crossfade
  const tabs = $$(".who-tabs [role=tab]");
  const panel = $(".who-panel");
  if (tabs.length && panel) {
    const show = (t, focus) => {
      tabs.forEach((o) => { const on = o === t; o.setAttribute("aria-selected", String(on)); o.tabIndex = on ? 0 : -1; });
      panel.setAttribute("aria-labelledby", t.id);
      if (focus) t.focus();
      panel.classList.add("swap");
      setTimeout(() => {
        $(".who-name", panel).textContent = t.textContent;
        $('[data-f="role"]', panel).textContent = t.dataset.role;
        $('[data-f="effect"]', panel).textContent = t.dataset.effect;
        panel.classList.remove("swap");
      }, reduce ? 0 : 150);
    };
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => show(t));
      t.addEventListener("keydown", (e) => {
        const d = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
        if (!d) return;
        e.preventDefault();
        show(tabs[(i + d + tabs.length) % tabs.length], true);
      });
    });
  }

  // license scanner: looks up each npm package's license, then classifies it
  const scanner = $(".scanner");
  if (scanner) {
    const input = $(".scan-input", scanner), run = $(".scan-run", scanner), out = $(".scan-out", scanner);
    const verdictEl = $(".scan-verdict", scanner), list = $(".scan-list", scanner), clear = $(".scan-clear", scanner);
    const TREE_PREFIX = new RegExp("^[\\s\\u2502\\u251c\\u2514\\u2500|`+*-]+");
    const RANK = { permissive: 0, review: 1, unknown: 2 };
    const tokenRank = (tok) => {
      const u = tok.trim().toUpperCase();
      if (!u || /^(UNLICENSED|NONE|PROPRIETARY|COMMERCIAL)/.test(u) || u.startsWith("SEE LICENSE")) return "unknown";
      if (/^(AGPL|GPL|SSPL|LGPL|MPL|EPL|CDDL|CPL|EUPL|OSL)/.test(u)) return "review";
      if (/^(MIT|ISC|0BSD|BSD|APACHE|UNLICENSE$|CC0|ZLIB|BLUEOAK|PYTHON)/.test(u)) return "permissive";
      return "unknown";
    };
    const classify = (lic) => {
      if (!lic) return "unknown";
      const expr = lic.replace(/[()]/g, "");
      const parts = expr.split(/\s+(?:OR|AND|WITH)\s+|\//i).map(tokenRank);
      const ranks = parts.map((r) => RANK[r]);
      const pick = / OR /i.test(expr) ? Math.min(...ranks) : Math.max(...ranks);
      return Object.keys(RANK).find((k) => RANK[k] === pick);
    };
    const licenseOf = (d) => {
      if (typeof d.license === "string") return d.license;
      if (d.license && d.license.type) return d.license.type;
      if (Array.isArray(d.licenses) && d.licenses.length) return d.licenses.map((l) => l.type || l).join(" OR ");
      return "";
    };
    const parse = (text) => {
      const raw = text.trim(); const names = new Map();
      if (!raw) return [];
      if (raw.startsWith("{")) {
        const pkg = JSON.parse(raw);
        ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"].forEach((k) =>
          Object.entries(pkg[k] || {}).forEach(([n, v]) => names.set(n, String(v))));
      } else {
        raw.split(/[\n,]+/).map((l) => l.trim().replace(TREE_PREFIX, "")).filter(Boolean).forEach((l) => {
          const m = l.match(/^(@?[^@\s]+(?:\/[^@\s]+)?)(?:@(\S+))?$/);
          if (m) names.set(m[1], m[2] || "latest");
        });
      }
      return [...names].map(([name, range]) => ({ name, range }));
    };
    const lookup = async (pkg) => {
      try {
        const r = await fetch(`https://registry.npmjs.org/${pkg.name.replace("/", "%2F")}/latest`);
        if (!r.ok) return { ...pkg, status: "error", note: r.status === 404 ? "Package not found" : "Lookup failed" };
        const d = await r.json(); const lic = licenseOf(d);
        return { ...pkg, version: d.version, license: lic, status: classify(lic) };
      } catch (_) { return { ...pkg, status: "error", note: "Could not reach the registry" }; }
    };
    const LABEL = { permissive: "Permissive", review: "Review", unknown: "Unknown", error: "Not checked" };
    const HINT = {
      permissive: "Allowed, with conditions. Keep the copyright and license notice.",
      review: "Copyleft or sharing terms may apply to your own code. Review before release.",
      unknown: "No clear permission found. Hold the release until this is resolved.",
    };
    const render = (rows) => {
      list.textContent = "";
      rows.forEach((r, i) => {
        const li = document.createElement("li"); li.className = "scan-row " + r.status; li.style.setProperty("--i", Math.min(i, 12));
        const name = document.createElement("span"); name.className = "scan-name"; name.textContent = r.name + (r.version ? " " + r.version : "");
        const lic = document.createElement("span"); lic.className = "scan-lic"; lic.textContent = r.status === "error" ? r.note : r.license || "No license field";
        const chip = document.createElement("span"); chip.className = "scan-chip"; chip.textContent = LABEL[r.status];
        const hint = document.createElement("span"); hint.className = "scan-hint"; hint.textContent = r.status === "error" ? "Check this one by hand." : HINT[r.status];
        li.append(name, lic, chip, hint); list.append(li);
      });
      const c = (s) => rows.filter((r) => r.status === s).length;
      const bad = c("unknown") + c("error"), rev = c("review");
      verdictEl.className = "scan-verdict " + (bad ? "bad" : rev ? "mid" : "ok");
      verdictEl.textContent = bad
        ? `Hold the release: ${bad} of ${rows.length} package${rows.length > 1 ? "s" : ""} ${bad > 1 ? "have" : "has"} no clear license or could not be checked.`
        : rev
          ? `Review needed: ${rev} of ${rows.length} package${rows.length > 1 ? "s" : ""} carry${rev > 1 ? "" : "s"} copyleft or sharing terms.`
          : `No conflicts found in these ${rows.length} direct package${rows.length > 1 ? "s" : ""}. Keep their notices, and check transitive dependencies too.`;
      out.hidden = false; clear.hidden = false;
    };
    run.addEventListener("click", async () => {
      let pkgs;
      try { pkgs = parse(input.value); } catch (_) { verdictEl.className = "scan-verdict bad"; verdictEl.textContent = "That does not look like valid JSON. Paste your package.json, or one package name per line."; list.textContent = ""; out.hidden = false; return; }
      if (!pkgs.length) { input.focus(); return; }
      pkgs = pkgs.slice(0, 60);
      run.disabled = true; run.textContent = "Scanning…";
      verdictEl.className = "scan-verdict"; verdictEl.textContent = `Checking ${pkgs.length} package${pkgs.length > 1 ? "s" : ""}…`; list.textContent = ""; out.hidden = false;
      const results = []; let next = 0;
      await Promise.all(Array.from({ length: Math.min(6, pkgs.length) }, async () => {
        while (next < pkgs.length) { const i = next++; results[i] = await lookup(pkgs[i]); }
      }));
      render(results);
      run.disabled = false; run.textContent = "Scan again";
    });
    const gbtn = $(".guide-btn", scanner);
    gbtn.addEventListener("click", () => gbtn.setAttribute("aria-expanded", String(gbtn.getAttribute("aria-expanded") !== "true")));
    $$(".cmd-copy", scanner).forEach((b) => b.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = "Copied"; } catch (_) { b.textContent = "Press Ctrl+C"; }
      setTimeout(() => { b.textContent = "Copy"; }, 1500);
    }));
    $(".scan-example", scanner).addEventListener("click", () => {
      input.value = JSON.stringify({ dependencies: { react: "^18.2.0", express: "^4.18.0", lodash: "^4.17.21", axios: "^1.6.0" } }, null, 2);
      input.focus();
    });
    clear.addEventListener("click", () => { input.value = ""; out.hidden = true; clear.hidden = true; run.textContent = "Scan licenses"; input.focus(); });
  }

  // self-check: eight checks, remembered on this device
  const checks = $$("[data-check]");
  const verdict = $(".verdict");
  if (checks.length && verdict) {
    const saved = store.get("spic:checks", []);
    checks.forEach((c, i) => { c.checked = !!saved[i]; });
    const update = () => {
      const n = checks.filter((c) => c.checked).length, total = checks.length;
      store.set("spic:checks", checks.map((c) => c.checked));
      $(".v-meter", verdict).style.setProperty("--v", n / total);
      $(".v-count b", verdict).textContent = n;
      const ok = n === total;
      verdict.classList.toggle("ok", ok);
      $(".v-title", verdict).textContent = ok ? "Ready to ship" : n === 0 ? "Hold the release" : `Hold the release: ${total - n} open`;
      $(".v-body", verdict).textContent = ok
        ? "Every check passes. Keep the component register, notices, and approvals with the release."
        : "An unknown license or unresolved ownership claim should block the affected release until it is reviewed.";
    };
    checks.forEach((c) => c.addEventListener("change", update));
    $(".v-reset", verdict).addEventListener("click", () => { checks.forEach((c) => { c.checked = false; }); update(); });
    update();
  }

  // pledge: six commitments unlock signing; the card stays on this device
  const pledges = $$("[data-pledge]");
  const form = $(".pledge-sign");
  const pcard = $(".pledge-card");
  if (pledges.length && form && pcard) {
    const btn = $(".sign-btn", form), hint = $(".sign-hint", form), nameIn = form.elements.name;
    const refresh = () => {
      const n = pledges.filter((p) => p.checked).length;
      btn.disabled = n < pledges.length;
      hint.textContent = n < pledges.length ? `${pledges.length - n} of ${pledges.length} commitments left. Your name stays on this device.` : "All six ticked. Your name stays on this device.";
    };
    const showCard = (rec) => {
      $(".pc-name", pcard).textContent = rec.name ? `Signed by ${rec.name}` : "Signed";
      $(".pc-date", pcard).textContent = rec.date;
      form.hidden = true; pcard.hidden = false;
    };
    pledges.forEach((p) => p.addEventListener("change", refresh));
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      if (btn.disabled) return;
      const rec = { name: nameIn.value.trim().slice(0, 60), date: new Date().toLocaleDateString("en-PH", { year: "numeric", month: "long", day: "numeric" }) };
      store.set("spic:pledge", rec);
      showCard(rec);
    });
    $(".pc-undo", pcard).addEventListener("click", () => { pcard.hidden = true; form.hidden = false; store.set("spic:pledge", null); nameIn.focus(); });
    $(".pc-copy", pcard).addEventListener("click", async (e) => {
      const lines = pledges.map((p) => "• " + p.closest("label").querySelector("b").textContent);
      const rec = store.get("spic:pledge", {}) || {};
      const text = `A deadline is not a license.\n${rec.name ? rec.name + " pledged" : "I pledged"} to:\n${lines.join("\n")}\n#LicensedToShip`;
      try { await navigator.clipboard.writeText(text); e.target.textContent = "Copied"; } catch (_) { e.target.textContent = "Copy failed"; }
      setTimeout(() => { e.target.textContent = "Copy pledge text"; }, 1600);
    });
    // certificate: drawn on a canvas, then wrapped in a one-page A4 PDF (no libraries)
    const wrapText = (ctx, text, x, y, maxW, lh) => {
      const words = text.split(" "); let line = "";
      words.forEach((w) => {
        const test = line ? line + " " + w : w;
        if (ctx.measureText(test).width > maxW && line) { ctx.fillText(line, x, y); line = w; y += lh; } else line = test;
      });
      ctx.fillText(line, x, y); return y + lh;
    };
    const drawCertificate = async (rec) => {
      await Promise.all(['500 64px "Manrope"', '400 28px "Onest"', '500 24px "JetBrains Mono"'].map((f) => document.fonts.load(f).catch(() => {})));
      const W = 2339, H = 1654; // A4 landscape at 200 dpi
      const c = document.createElement("canvas"); c.width = W; c.height = H;
      const x = c.getContext("2d");
      x.fillStyle = "#050a1f"; x.fillRect(0, 0, W, H);
      const g = x.createRadialGradient(W / 2, H * 1.25, 100, W / 2, H * 1.25, H * 1.15);
      g.addColorStop(0, "#2f5cf0"); g.addColorStop(0.35, "#1d3cc0"); g.addColorStop(0.7, "#10206b"); g.addColorStop(1, "#050a1f");
      x.fillStyle = g; x.fillRect(0, 0, W, H);
      x.strokeStyle = "rgba(190,210,255,.55)"; x.lineWidth = 3; x.strokeRect(70, 70, W - 140, H - 140);
      x.strokeStyle = "rgba(190,210,255,.22)"; x.lineWidth = 2; x.strokeRect(92, 92, W - 184, H - 184);
      x.textAlign = "center"; x.fillStyle = "#fff";
      x.beginPath(); x.arc(W / 2, 250, 62, 0, Math.PI * 2); x.fill();
      x.save(); x.translate(W / 2 - 46, 250 - 46); x.scale(92 / 64, 92 / 64);
      x.strokeStyle = "#0a1440"; x.lineCap = "round"; x.lineJoin = "round";
      x.lineWidth = 4.5; x.stroke(new Path2D("M21 21 11 32l10 11M43 21l10 11-10 11"));
      x.lineWidth = 5; x.stroke(new Path2D("m26 33 5 5 9-12")); x.restore(); x.fillStyle = "#cfe0ff"; x.font = '500 30px "JetBrains Mono", monospace';
      x.fillText("CERTIFICATE OF PLEDGE", W / 2, 400);
      x.fillStyle = "#fff"; x.font = '500 124px "Manrope", sans-serif'; x.fillText("A deadline is not a license.", W / 2, 540);
      x.fillStyle = "#dbe6ff"; x.font = '400 38px "Onest", sans-serif'; x.fillText("This certifies that", W / 2, 640);
      const name = rec.name || "A committed IT professional";
      x.fillStyle = "#fff"; x.font = '500 96px "Manrope", sans-serif'; x.fillText(name, W / 2, 770);
      x.strokeStyle = "rgba(255,255,255,.55)"; x.lineWidth = 2; const nw = Math.min(x.measureText(name).width + 120, W - 400);
      x.beginPath(); x.moveTo(W / 2 - nw / 2, 805); x.lineTo(W / 2 + nw / 2, 805); x.stroke();
      x.fillStyle = "#dbe6ff"; x.font = '400 38px "Onest", sans-serif'; x.fillText("has pledged to uphold intellectual property rights and professional ethics in software:", W / 2, 885);
      const items = pledges.map((p) => p.closest("label").querySelector("b").textContent);
      x.textAlign = "left"; x.font = '500 40px "Manrope", sans-serif';
      items.forEach((t, i) => {
        const col = i % 2, row = Math.floor(i / 2), px = col ? W / 2 + 70 : 310, py = 985 + row * 92;
        x.fillStyle = "#fff"; x.beginPath(); x.arc(px, py - 13, 17, 0, Math.PI * 2); x.fill();
        x.strokeStyle = "#0a1440"; x.lineWidth = 5; x.lineCap = "round"; x.lineJoin = "round";
        x.beginPath(); x.moveTo(px - 8, py - 13); x.lineTo(px - 2, py - 6); x.lineTo(px + 9, py - 21); x.stroke();
        x.fillStyle = "#fff"; x.fillText(t, px + 44, py);
      });
      x.textAlign = "center"; x.fillStyle = "#cfe0ff"; x.font = '500 28px "JetBrains Mono", monospace';
      x.fillText(rec.date, W / 2, 1345);
      x.fillStyle = "#dbe6ff"; x.font = '400 30px "Onest", sans-serif';
      x.fillText("Licensed to Ship  ·  SPIC Final Project  ·  Intellectual Property Violations and Professional Ethics in Software Development", W / 2, 1480);
      return c;
    };
    const makePdf = (canvas) => {
      const jpg = atob(canvas.toDataURL("image/jpeg", 0.92).split(",")[1]);
      const img = Uint8Array.from(jpg, (ch) => ch.charCodeAt(0));
      const enc = new TextEncoder(), parts = [], offs = []; let len = 0;
      const push = (b) => { const u = typeof b === "string" ? enc.encode(b) : b; parts.push(u); len += u.length; };
      const obj = (n, body) => { offs[n] = len; push(`${n} 0 obj\n${body}\nendobj\n`); };
      push("%PDF-1.4\n");
      obj(1, "<< /Type /Catalog /Pages 2 0 R >>");
      obj(2, "<< /Type /Pages /Kids [3 0 R] /Count 1 >>");
      obj(3, "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>");
      offs[4] = len; push(`4 0 obj\n<< /Type /XObject /Subtype /Image /Width ${canvas.width} /Height ${canvas.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${img.length} >>\nstream\n`); push(img); push("\nendstream\nendobj\n");
      const cs = "q 842 0 0 595 0 0 cm /Im0 Do Q";
      obj(5, `<< /Length ${cs.length} >>\nstream\n${cs}\nendstream`);
      const xref = len; push(`xref\n0 6\n0000000000 65535 f \n`);
      for (let i = 1; i <= 5; i++) push(String(offs[i]).padStart(10, "0") + " 00000 n \n");
      push(`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`);
      return new Blob(parts, { type: "application/pdf" });
    };
    $(".pc-pdf", pcard).addEventListener("click", async (e) => {
      const b = e.currentTarget, label = b.textContent; b.disabled = true; b.textContent = "Preparing…";
      try {
        const rec = store.get("spic:pledge", {}) || {};
        const blob = makePdf(await drawCertificate(rec));
        const url = URL.createObjectURL(blob), a = document.createElement("a");
        a.href = url; a.download = "Licensed-to-Ship-Pledge-Certificate.pdf"; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
        b.textContent = "Downloaded";
      } catch (_) { b.textContent = "Could not create PDF"; }
      setTimeout(() => { b.textContent = label; b.disabled = false; }, 1800);
    });
    const rec = store.get("spic:pledge", null);
    if (rec) { pledges.forEach((p) => { p.checked = true; }); nameIn.value = rec.name || ""; showCard(rec); }
    refresh();
  }

  /* ---------- home: resume where you stopped ---------- */
  if ($(".home")) {
    try {
      const last = JSON.parse(localStorage.getItem("spic:last") || "null");
      if (last && last.chapter) {
        const row = $(`[data-chapter-link="${last.chapter}"]`);
        if (row) {
          row.href = `chapter-${last.chapter}.html#${last.id}`;
          const tag = $(".resume", row);
          tag.hidden = false;
        }
        const hero = $(".resume-hero");
        if (hero && last.label) {
          hero.href = `chapter-${last.chapter}.html#${last.id}`;
          hero.textContent = `Continue § ${last.chapter} · ${last.label}`;
          hero.hidden = false;
        }
      }
    } catch (_) { /* storage unavailable */ }
  }
})();
