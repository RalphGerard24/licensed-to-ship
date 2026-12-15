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
