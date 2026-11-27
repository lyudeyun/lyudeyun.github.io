(function () {
  var root = document.documentElement;
  root.classList.add("js");

  // ---- Theme toggle ----
  var toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var current = root.getAttribute("data-theme") || "light";
      var next = current === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
    });
  }

  // ---- News: show first N, collapse the rest ----
  var newsList = document.getElementById("newsList");
  var newsToggle = document.getElementById("newsToggle");
  if (newsList && newsToggle) {
    var NEWS_VISIBLE = parseInt(newsList.getAttribute("data-visible"), 10) || 6;
    var items = newsList.querySelectorAll("li");
    if (items.length > NEWS_VISIBLE) {
      for (var i = NEWS_VISIBLE; i < items.length; i++) items[i].classList.add("extra");
      newsList.classList.add("collapsed");
      newsToggle.hidden = false;
      var label = function () {
        var open = !newsList.classList.contains("collapsed");
        newsToggle.classList.toggle("open", open);
        newsToggle.firstChild.textContent = open ? "Show less " : "Show all " + items.length + " news ";
      };
      label();
      newsToggle.addEventListener("click", function () {
        newsList.classList.toggle("collapsed");
        label();
      });
    }
  }

  // ---- Publications: group by type or by year; chips filter within the current grouping ----
  var byType = document.getElementById("pubsByType");
  var typeFilters = document.querySelector(".filters");
  var byYear = null, yearFilters = null;
  var pubView = "type";
  var pubFilter = "all";
  try { if (localStorage.getItem("pubView") === "year") pubView = "year"; } catch (e) {}

  function chip(label, key, active) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "filter" + (active ? " active" : "");
    b.setAttribute("data-filter", key);
    b.textContent = label;
    return b;
  }

  function buildYearView() {
    byYear = document.createElement("div");
    byYear.id = "pubsByYear";
    var buckets = {}, keys = [];
    byType.querySelectorAll(".pub").forEach(function (a) {
      var y = a.getAttribute("data-year") || "other";
      if (!buckets[y]) { buckets[y] = []; keys.push(y); }
      var clone = a.cloneNode(true);
      clone.classList.remove("hidden");
      clone.classList.add("in");
      buckets[y].push(clone);
    });
    keys.sort(function (a, b) {
      if (a === "other") return 1;
      if (b === "other") return -1;
      return b - a;
    });
    yearFilters = document.createElement("div");
    yearFilters.className = "filters";
    yearFilters.setAttribute("role", "group");
    yearFilters.setAttribute("aria-label", "Filter publications by year");
    yearFilters.appendChild(chip("All", "all", true));
    keys.forEach(function (y) {
      var onlyPatents = buckets[y].every(function (a) { return a.getAttribute("data-type") === "patent"; });
      var label = y === "other" ? (onlyPatents ? "Patents" : "Other") : y;
      var g = document.createElement("div");
      g.className = "pub-group";
      g.setAttribute("data-key", y);
      var h = document.createElement("h3");
      h.className = "sub-title";
      h.textContent = label;
      g.appendChild(h);
      buckets[y].forEach(function (a) { g.appendChild(a); });
      byYear.appendChild(g);
      yearFilters.appendChild(chip(label, y, false));
    });
    byType.parentNode.insertBefore(byYear, byType.nextSibling);
    typeFilters.parentNode.insertBefore(yearFilters, typeFilters.nextSibling);
    bindChips(yearFilters);
  }

  function applyPubs() {
    if (!byType || !typeFilters) return;
    if (pubView === "year" && !byYear) buildYearView();
    var isYear = pubView === "year";
    byType.hidden = isYear;
    typeFilters.hidden = isYear;
    if (byYear) { byYear.hidden = !isYear; yearFilters.hidden = !isYear; }
    var chips = isYear ? yearFilters : typeFilters;
    chips.querySelectorAll(".filter").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-filter") === pubFilter);
    });
    if (isYear) {
      byYear.querySelectorAll(".pub-group").forEach(function (g) {
        g.classList.toggle("hidden", pubFilter !== "all" && g.getAttribute("data-key") !== pubFilter);
      });
    } else {
      byType.querySelectorAll(".pub-group").forEach(function (g) {
        g.classList.toggle("hidden", pubFilter !== "all" && g.getAttribute("data-type") !== pubFilter);
      });
    }
    document.querySelectorAll(".view-toggle button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === pubView);
    });
  }

  function bindChips(container) {
    container.querySelectorAll(".filter").forEach(function (btn) {
      btn.addEventListener("click", function () {
        pubFilter = btn.getAttribute("data-filter");
        applyPubs();
      });
    });
  }

  if (typeFilters) bindChips(typeFilters);
  document.querySelectorAll(".view-toggle button").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var v = btn.getAttribute("data-view");
      if (v === pubView) return;
      pubView = v;
      pubFilter = "all";
      try { localStorage.setItem("pubView", pubView); } catch (e) {}
      applyPubs();
    });
  });
  if (pubView !== "type") applyPubs();

  // ---- Scroll spy for nav + topbar border + back-to-top ----
  var navLinks = document.querySelectorAll(".nav a");
  var sections = Array.prototype.map.call(navLinks, function (a) {
    return document.querySelector(a.getAttribute("href"));
  });
  var topbar = document.querySelector(".topbar");
  var toTop = document.querySelector(".to-top");
  function onScroll() {
    var y = window.scrollY;
    if (topbar) topbar.classList.toggle("scrolled", y > 8);
    if (toTop) toTop.classList.toggle("show", y > 600);
    var active = -1;
    sections.forEach(function (s, i) {
      if (s && s.getBoundingClientRect().top < 140) active = i;
    });
    if (window.innerHeight + y >= document.body.scrollHeight - 4) active = sections.length - 1;
    navLinks.forEach(function (a, i) { a.classList.toggle("active", i === active); });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ---- Reveal on scroll ----
  var revealTargets = document.querySelectorAll(".pub, .card, .timeline li, .callout");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -40px 0px" });
    revealTargets.forEach(function (el) { el.classList.add("reveal"); io.observe(el); });
  }

  // ---- Interactive 4-stage animation for the research story diagram ----
  (function initStoryDiagram() {
    var svg = document.getElementById("figStory");
    if (!svg) return;
    var figure = svg.closest(".diagram");
    if (!figure) return;

    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var badPath = document.getElementById("figBadPath");
    var fixPath = document.getElementById("figFixPath");
    var enfPath = document.getElementById("figEnfPath");
    var curveMask = document.getElementById("figExplainCurveMask");
    var upMask = document.getElementById("figExplainUpMask");
    var linkFixMask = document.getElementById("figLinkFixMask");
    var linkEnfMask = document.getElementById("figLinkEnfMask");
    if (!badPath || !fixPath || !enfPath || !curveMask || !upMask || !linkFixMask || !linkEnfMask) return;

    var badDots = svg.querySelectorAll("#figBadDots circle");
    var fixDots = svg.querySelectorAll("#figFixDots circle");
    var enfDots = svg.querySelectorAll("#figEnfDots circle");
    var egoStart = document.getElementById("figEgoStart");
    var carBad = document.getElementById("figCarBad");
    var carFix = document.getElementById("figCarFix");
    var carEnf = document.getElementById("figCarEnf");
    var collision = document.getElementById("figCollision");
    var decision = document.getElementById("figDecision");
    var num2 = document.getElementById("figNum2");
    var num3 = document.getElementById("figNum3");
    var num4 = document.getElementById("figNum4");
    var fixGoal = document.getElementById("figFixGoal");
    var enfWrap = document.getElementById("figEnfWrap");
    var hazard = document.getElementById("figHazard");
    var enfNode = document.getElementById("figEnfNode");
    var enfGoal = document.getElementById("figEnfGoal");
    var netBadWrap = document.getElementById("figNetBadWrap");
    var netFixWrap = document.getElementById("figNetFixWrap");
    var stage1 = svg.querySelector(".fig-stage-1");
    var stage2 = svg.querySelector(".fig-stage-2");
    var stage3 = svg.querySelector(".fig-stage-3");
    var stage4 = svg.querySelector(".fig-stage-4");
    var stepCards = document.querySelectorAll("#about .steps .step");

    var L_BAD = badPath.getTotalLength();
    var L_FIX = fixPath.getTotalLength();
    var L_ENF = enfPath.getTotalLength();
    var L_CURVE = curveMask.getTotalLength();
    var L_UP = upMask.getTotalLength();
    var L_LINK = linkFixMask.getTotalLength();
    var L_LINK_ENF = linkEnfMask.getTotalLength();

    [
      [badPath, L_BAD],
      [fixPath, L_FIX],
      [enfPath, L_ENF],
      [curveMask, L_CURVE],
      [upMask, L_UP],
      [linkFixMask, L_LINK],
      [linkEnfMask, L_LINK_ENF]
    ].forEach(function (pair) {
      pair[0].style.strokeDasharray = pair[1];
    });

    function clamp01(v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    function easeInOut(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
    function easeOut(t) { return 1 - Math.pow(1 - t, 3); }

    function setActiveCard(idx) {
      stepCards.forEach(function (c, i) { c.classList.toggle("is-active", i === idx); });
    }

    function setStaticFull() {
      badPath.style.strokeDashoffset = 0;
      fixPath.style.strokeDashoffset = 0;
      enfPath.style.strokeDashoffset = 0;
      curveMask.style.strokeDashoffset = 0;
      upMask.style.strokeDashoffset = 0;
      linkFixMask.style.strokeDashoffset = 0;
      linkEnfMask.style.strokeDashoffset = 0;
      badDots.forEach(function (d) { d.style.opacity = 1; });
      fixDots.forEach(function (d) { d.style.opacity = 1; });
      enfDots.forEach(function (d) { d.style.opacity = 1; });
      egoStart.style.opacity = 1;
      carBad.style.opacity = 0;
      carFix.style.opacity = 0;
      carEnf.style.opacity = 0;
      collision.style.opacity = 1;
      decision.style.opacity = 1;
      num2.style.opacity = 1;
      num3.style.opacity = 1;
      num4.style.opacity = 1;
      fixGoal.style.opacity = 1;
      netBadWrap.style.opacity = 1;
      netFixWrap.style.opacity = 1;
      enfWrap.style.opacity = 1;
      hazard.style.opacity = 1;
      enfNode.style.opacity = 1;
      enfGoal.style.opacity = 1;
      stage1.classList.remove("is-pulsing");
      stage2.classList.remove("is-pulsing");
      stage3.classList.remove("is-pulsing");
      stage4.classList.remove("is-pulsing");
      setActiveCard(-1);
    }

    // Play / replay / pause control in top-left corner of the diagram
    var ctrl = document.createElement("button");
    ctrl.type = "button";
    ctrl.className = "fig-ctrl";
    figure.appendChild(ctrl);

    var playing = !reduceMotion;
    var finishedOnce = reduceMotion;
    var inView = true;
    var hoveredStep = 0;
    var rafId = 0;
    var lastTs = 0;
    var elapsed = 0;
    var PLAY_DURATION = 10450; // ms for one calm 4-stage walkthrough, then rest on full static diagram
    var pulsedCollision = false;

    function updateCtrl() {
      if (playing) {
        ctrl.setAttribute("aria-label", "Pause animation");
        ctrl.title = "Pause animation";
        ctrl.innerHTML = '<i class="fa-solid fa-pause"></i>';
      } else {
        ctrl.setAttribute("aria-label", "Replay animation");
        ctrl.title = "Replay animation";
        ctrl.innerHTML = '<i class="fa-solid fa-rotate-right"></i>';
      }
    }

    function placeCarOnPath(carEl, pathEl, totalLen, progress, fadeIn, fadeOut) {
      var dist = totalLen * progress;
      var pt = pathEl.getPointAtLength(dist);
      var ptNext = pathEl.getPointAtLength(Math.min(totalLen, dist + 2));
      var ptPrev = pathEl.getPointAtLength(Math.max(0, dist - 2));
      var angle = Math.atan2(ptNext.y - ptPrev.y, ptNext.x - ptPrev.x) * (180 / Math.PI);
      carEl.style.opacity = fadeIn * (1 - fadeOut);
      carEl.setAttribute("transform", "translate(" + pt.x.toFixed(1) + " " + pt.y.toFixed(1) + ") rotate(" + angle.toFixed(1) + ")");
    }

    function render(ms) {
      var t = ms / 1000; // 0 .. 10.45s

      if (t < 0.08) pulsedCollision = false;

      // --- Stage 1: Find (0.0s -> 2.5s) ---
      var pDrive = easeInOut(clamp01((t - 0.15) / 1.8));
      var carX = 39 + (339 - 39) * pDrive;
      var badTrailLen = clamp01((carX - 56) / (316 - 56));
      badPath.style.strokeDashoffset = L_BAD * (1 - badTrailLen);

      badDots.forEach(function (d) {
        var dx = parseFloat(d.getAttribute("data-x"));
        d.style.opacity = carX >= dx ? 1 : 0;
      });

      var pImpact = clamp01((t - 1.9) / 0.35);
      egoStart.style.opacity = pDrive > 0.02 ? (t >= 10.1 ? 1 : 0.25) : 1;
      if (t < 2.25) {
        carBad.style.opacity = 1 - pImpact;
        carBad.setAttribute("transform", "translate(" + carX.toFixed(1) + " 140)");
      } else {
        carBad.style.opacity = 0;
      }
      collision.style.opacity = easeOut(pImpact);
      if (pImpact > 0.15 && !pulsedCollision) {
        pulsedCollision = true;
        stage1.classList.remove("is-pulsing");
        void svg.offsetWidth;
        stage1.classList.add("is-pulsing");
      }

      // --- Stage 2: Explain (2.5s -> 4.9s) ---
      var pCurve = easeInOut(clamp01((t - 2.55) / 1.1));
      var pUp = easeInOut(clamp01((t - 3.7) / 0.8));
      curveMask.style.strokeDashoffset = L_CURVE * (1 - pCurve);
      num2.style.opacity = clamp01((pCurve - 0.35) / 0.3);
      decision.style.opacity = clamp01((t - 3.5) / 0.25);
      upMask.style.strokeDashoffset = L_UP * (1 - pUp);
      netBadWrap.style.opacity = 0.38 + 0.62 * clamp01((t - 4.2) / 0.45);
      stage2.classList.toggle("is-pulsing", t >= 3.6 && t < 5.05);

      // --- Stage 3: Fix (5.0s -> 7.5s) ---
      var pNetFix = clamp01((t - 5.0) / 0.4);
      var pLinkFix = easeOut(clamp01((t - 5.25) / 0.4));
      var pFixDrive = easeInOut(clamp01((t - 5.45) / 1.75));
      netFixWrap.style.opacity = 0.38 + 0.62 * pNetFix;
      linkFixMask.style.strokeDashoffset = L_LINK * (1 - pLinkFix);
      fixPath.style.strokeDashoffset = L_FIX * (1 - pFixDrive);
      fixDots.forEach(function (d) {
        var dt = parseFloat(d.getAttribute("data-t"));
        d.style.opacity = pFixDrive >= dt ? 1 : 0;
      });
      num3.style.opacity = clamp01((pFixDrive - 0.65) / 0.2);

      var pFixArrive = clamp01((t - 7.15) / 0.3);
      if (t >= 5.45 && t < 7.45) {
        placeCarOnPath(carFix, fixPath, L_FIX, pFixDrive, clamp01((t - 5.45) / 0.15), pFixArrive);
      } else {
        carFix.style.opacity = 0;
      }
      fixGoal.style.opacity = easeOut(pFixArrive);
      stage3.classList.toggle("is-pulsing", t >= 5.05 && t < 7.45);

      // --- Stage 4: Enforce (7.5s -> 10.4s) ---
      var pHazard = easeOut(clamp01((t - 7.5) / 0.4));
      var pEnfWrap = clamp01((t - 7.65) / 0.35);
      var pLinkEnf = easeOut(clamp01((t - 7.85) / 0.4));
      var pEnfDrive = easeInOut(clamp01((t - 8.1) / 1.9));
      hazard.style.opacity = pHazard;
      enfWrap.style.opacity = 0.35 + 0.65 * pEnfWrap;
      linkEnfMask.style.strokeDashoffset = L_LINK_ENF * (1 - pLinkEnf);
      enfNode.style.opacity = clamp01((t - 8.15) / 0.25);
      enfPath.style.strokeDashoffset = L_ENF * (1 - pEnfDrive);
      enfDots.forEach(function (d) {
        var dt = parseFloat(d.getAttribute("data-t"));
        d.style.opacity = pEnfDrive >= dt ? 1 : 0;
      });
      num4.style.opacity = clamp01((pEnfDrive - 0.6) / 0.2);

      var pEnfArrive = clamp01((t - 9.95) / 0.35);
      if (t >= 8.1 && t < 10.35) {
        placeCarOnPath(carEnf, enfPath, L_ENF, pEnfDrive, clamp01((t - 8.1) / 0.15), pEnfArrive);
      } else {
        carEnf.style.opacity = 0;
      }
      enfGoal.style.opacity = easeOut(pEnfArrive);
      stage4.classList.toggle("is-pulsing", t >= 7.8 && t < 10.3);

      // Sync subtle card border with active phase
      if (t < 2.5) setActiveCard(0);
      else if (t < 5.0) setActiveCard(1);
      else if (t < 7.5) setActiveCard(2);
      else if (t < 10.35) setActiveCard(3);
      else setActiveCard(-1);
    }

    function stopToStatic() {
      playing = false;
      if (rafId) { window.cancelAnimationFrame(rafId); rafId = 0; }
      setStaticFull();
      updateCtrl();
    }

    function tick(ts) {
      if (!playing || !inView || hoveredStep) {
        rafId = 0;
        return;
      }
      if (!lastTs) lastTs = ts;
      elapsed += (ts - lastTs);
      lastTs = ts;
      if (elapsed >= PLAY_DURATION) {
        finishedOnce = true;
        stopToStatic();
        return;
      }
      render(elapsed);
      rafId = window.requestAnimationFrame(tick);
    }

    function start() {
      if (!playing || !inView || hoveredStep || rafId) return;
      lastTs = 0;
      rafId = window.requestAnimationFrame(tick);
    }

    ctrl.addEventListener("click", function () {
      if (playing) {
        finishedOnce = true;
        stopToStatic();
      } else {
        hoveredStep = 0;
        figure.removeAttribute("data-focus");
        elapsed = 0;
        pulsedCollision = false;
        playing = true;
        updateCtrl();
        render(0);
        start();
      }
    });

    // Hovering / focusing any of the 3 step cards spotlights that stage
    stepCards.forEach(function (card, idx) {
      var stageNum = idx + 1;
      function enter() {
        hoveredStep = stageNum;
        if (rafId) { window.cancelAnimationFrame(rafId); rafId = 0; }
        setStaticFull();
        figure.setAttribute("data-focus", String(stageNum));
        setActiveCard(idx);
      }
      function leave() {
        hoveredStep = 0;
        figure.removeAttribute("data-focus");
        if (!playing || finishedOnce) setStaticFull();
        else start();
      }
      card.addEventListener("mouseenter", enter);
      card.addEventListener("mouseleave", leave);
      card.addEventListener("focusin", enter);
      card.addEventListener("focusout", leave);
    });

    if ("IntersectionObserver" in window) {
      var figObserver = new IntersectionObserver(function (entries) {
        inView = entries[0].isIntersecting;
        if (inView && playing) start();
        else if (rafId) { window.cancelAnimationFrame(rafId); rafId = 0; }
      }, { threshold: 0.15 });
      figObserver.observe(figure);
    }

    updateCtrl();
    if (!playing) setStaticFull();
    else start();
  })();
})();
