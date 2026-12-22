// Small behaviours htmx does not cover. The CSP forbids inline handlers, so
// page-specific controls are initialized after navigation.
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // Reuse the same links and form submissions on compact screens.
  document.addEventListener("change", function (e) {
    var select = e.target;
    if (select.matches("[data-tier-select]")) {
      select.closest(".tiers").querySelectorAll(".tier a")[select.selectedIndex].click();
    } else if (select.matches("[data-sort-select]")) {
      select.form.querySelectorAll("button")[select.selectedIndex].click();
    }
  });

  document.addEventListener("htmx:afterSettle", function (e) {
    if (e.detail.target !== document.body) return;
    var alert = document.querySelector(".flash.error");
    if (alert) {
      alert.tabIndex = -1;
      alert.focus({ preventScroll: true });
      // Boosted navigation scrolls to the top after the settle event.
      requestAnimationFrame(function () {
        alert.scrollIntoView({ block: "center" });
      });
    }
  });

  // Edit and recent posts share the same drawer.
  function sync(box) {
    box.closest(".follow").querySelectorAll("[data-toggle]").forEach(function (trigger) {
      trigger.setAttribute("aria-expanded", trigger.dataset.toggle === box.dataset.open);
    });
  }

  function close(box) {
    box.replaceChildren();
    delete box.dataset.open;
    sync(box);
  }

  // shared with keys.js
  window.stalker = { close: close };

  // a row's posts/edit links toggle its box: a second click closes it without a request
  document.addEventListener("htmx:beforeRequest", function (e) {
    var el = e.detail && e.detail.elt;
    if (!el || !el.hasAttribute || !el.hasAttribute("data-toggle")) {
      return;
    }
    var box = document.querySelector(el.getAttribute("hx-target"));
    if (!box) {
      return;
    }
    if (box.dataset.open === el.dataset.toggle && box.childElementCount > 0) {
      e.preventDefault();
      close(box);
      return;
    }
    box.dataset.open = el.dataset.toggle;
    sync(box);
  });

  // SSE and refresh re-render a row's summary, arrow included
  document.addEventListener("htmx:afterSwap", function (e) {
    var summary = (e.detail && e.detail.target) || e.target;
    var row = summary && summary.closest && summary.closest(".follow");
    var box = row && row.querySelector(".posts");
    if (box) {
      sync(box);
    }
  });

  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-collapse], [data-reload]");
    if (!el) {
      return;
    }
    if (el.hasAttribute("data-reload")) {
      location.reload();
      return;
    }
    var box = el.closest(".posts");
    if (box) {
      e.preventDefault();
      close(box);
      box.closest(".follow").querySelector(".edit").focus();
    }
  });

  // an icon that fails to load (gone, or served over http only) gives way to the title's initial
  function brokenIcon(img) {
    var initial = document.createElement("span");
    initial.className = "icon none";
    initial.setAttribute("aria-hidden", "true");
    initial.textContent = img.dataset.initial || "";
    img.replaceWith(initial);
  }

  document.addEventListener(
    "error",
    function (e) {
      if (e.target.matches && e.target.matches("img.icon")) {
        brokenIcon(e.target);
      }
    },
    true
  );

  // this deferred script may run after some icons already failed
  document.querySelectorAll("img.icon").forEach(function (img) {
    if (img.complete && img.naturalWidth === 0) {
      brokenIcon(img);
    }
  });

  // the tuning dial's needle follows the channel being pointed at or focused
  var tuned = null;
  var currentDial = null;
  var stations = [];

  // where a station sits on the scale, in percent
  function position(station) {
    return parseFloat(station.getAttribute("x"));
  }

  function stationRow(station) {
    return document.getElementById("follow-" + station.dataset.follow);
  }

  function jump(row) {
    var link = row.querySelector("a.title") || row.querySelector(".toggle");
    link.focus({ preventScroll: true });
    tune(row);
    row.querySelector(".head").scrollIntoView({ block: "center" });
  }

  // A local filter keeps the tier, expanded posts and any unsaved edits intact.
  function setupFilter(dial) {
    var panel = document.getElementById("filter");
    if (!panel) return;
    var button = document.querySelector(".filter-toggle");
    var input = panel.querySelector("input");
    var status = panel.querySelector("[role=status]");
    var rows = Array.from(document.querySelectorAll(".follows .follow"));
    var ticks = Array.from(dial.querySelectorAll(".station"));

    function filter() {
      var query = input.value.trim().toLowerCase();
      var count = 0;
      rows.forEach(function (row) {
        var title = row.querySelector(".head .title");
        var text = title.textContent + " " + (title.href || "");
        row.hidden = !text.toLowerCase().includes(query);
        if (!row.hidden) count++;
      });
      status.textContent = count ? count + " of " + rows.length : "No matches";
      ticks.forEach(function (tick) {
        tick.classList.toggle("filtered", stationRow(tick).hidden);
      });
      updateStations(dial);
      if (tuned) tuned.classList.remove("tuned");
      tuned = null;
      var first = document.querySelector(".follows .follow:not([hidden])");
      if (first) {
        tune(stations.length ? stationRow(stations[stations.length - 1]) : first);
      } else {
        dial.querySelector("[data-tuned]").textContent = "No matches";
      }
    }

    function setOpen(open) {
      panel.hidden = !open;
      button.setAttribute("aria-expanded", open);
      if (!open) input.value = "";
      filter();
      (open ? input : button).focus();
    }

    input.addEventListener("input", filter);
    panel.addEventListener("keydown", function (e) {
      if (e.isComposing) return;
      if (e.key === "Enter" && e.target === input) {
        var first = rows.find(function (row) { return !row.hidden; });
        if (first) jump(first);
      } else if (e.key === "Escape") {
        e.preventDefault();
        setOpen(false);
      }
    });
    button.addEventListener("click", function () { setOpen(panel.hidden); });
    panel.querySelector("[data-clear]").addEventListener("click", function () { setOpen(false); });
    // History snapshots may have hidden rows but no saved input value.
    if (!panel.hidden) filter();
  }

  // Keyboard steps follow chronological order, even when the list is sorted by name.
  function updateStations(dial) {
    var scale = dial.querySelector(".scale");
    stations = Array.from(scale.querySelectorAll(".station:not(.filtered)")).sort(function (a, b) {
      return position(a) - position(b);
    });
    if (!stations.length) {
      ["tabindex", "role", "aria-label", "aria-valuemin", "aria-valuemax", "aria-valuenow", "aria-valuetext"].forEach(function (attr) {
        scale.removeAttribute(attr);
      });
      return;
    }
    scale.tabIndex = 0;
    scale.setAttribute("role", "slider");
    scale.setAttribute("aria-label", "Choose a follow by latest post. Press Enter to jump.");
    scale.setAttribute("aria-valuemin", "1");
    scale.setAttribute("aria-valuemax", stations.length);
    scale.setAttribute("aria-valuenow", stations.length);
  }

  function setupScale(dial) {
    var scale = dial.querySelector(".scale");
    updateStations(dial);
    function nearest(e) {
      var rect = scale.getBoundingClientRect();
      var x = 100 * (e.clientX - rect.left) / rect.width;
      return stations.reduce(function (a, b) {
        return Math.abs(position(a) - x) < Math.abs(position(b) - x) ? a : b;
      });
    }
    var picker = dial.querySelector(".station-picker");
    var list = picker.querySelector(".picker-list");
    var closeButton = picker.querySelector(".picker-head button");

    function dismiss() {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      picker.hidden = true;
      list.replaceChildren();
    }

    function outside(e) {
      if (!picker.contains(e.target)) dismiss();
    }

    function cancel() {
      dismiss();
      scale.focus({ preventScroll: true });
    }

    // An htmx history snapshot can include dynamically created buttons.
    dismiss();
    closeButton.addEventListener("click", cancel);
    picker.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        cancel();
      } else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
        var next = e.key === "ArrowUp" ? e.target.previousElementSibling : e.target.nextElementSibling;
        if (next && next.matches("button")) next.focus();
        else if (e.target === closeButton) list.firstElementChild.focus();
      } else {
        return;
      }
      e.preventDefault();
    });
    scale.addEventListener("pointermove", function (e) {
      if (picker.hidden && stations.length && e.pointerType === "mouse") tune(stationRow(nearest(e)));
    });
    scale.addEventListener("click", function (e) {
      if (!stations.length) return;
      var target = nearest(e);
      // The bright part of a spike is about 2.5 CSS pixels wide on every screen.
      // Give touch a little more tolerance when several lines coincide.
      var radius = (e.pointerType === "touch" ? 6 : 2.5) * 100 / scale.getBoundingClientRect().width;
      var nearby = stations.filter(function (tick) {
        return Math.abs(position(tick) - position(target)) <= radius;
      });
      if (nearby.length === 1) {
        jump(stationRow(target));
        return;
      }
      // Keep the previewed follow first, including when many timestamps are identical.
      nearby.sort(function (a, b) {
        if (a === b) return 0;
        if (a === target) return -1;
        if (b === target) return 1;
        return Math.abs(position(a) - position(target)) - Math.abs(position(b) - position(target));
      });
      picker.querySelector("strong").textContent = nearby.length + " follows here";
      picker.style.setProperty("--at", position(target));
      list.replaceChildren();
      nearby.forEach(function (tick) {
        var row = stationRow(tick);
        var option = document.createElement("button");
        option.type = "button";
        option.className = tick.getAttribute("class").match(/age-\w/)[0];
        var name = document.createElement("span");
        name.dir = "auto";
        name.textContent = row.querySelector(".head .title").textContent;
        var age = row.querySelector(".head .age");
        option.append(name, age ? age.cloneNode(true) : "");
        option.addEventListener("focus", function () { tune(row); });
        option.addEventListener("click", function () {
          dismiss();
          jump(row);
        });
        list.appendChild(option);
      });
      picker.hidden = false;
      document.addEventListener("pointerdown", outside);
      document.addEventListener("focusin", outside);
      list.firstElementChild.focus();
    });
    scale.addEventListener("keydown", function (e) {
      if (!stations.length || e.altKey || e.ctrlKey || e.metaKey) return;
      var index = Number(scale.getAttribute("aria-valuenow")) - 1;
      var last = stations.length - 1;
      switch (e.key) {
        case "ArrowLeft":
        case "ArrowDown": index = Math.max(0, index - 1); break;
        case "ArrowRight":
        case "ArrowUp": index = Math.min(last, index + 1); break;
        case "Home": index = 0; break;
        case "End": index = last; break;
        case "Enter":
        case " ": jump(stationRow(stations[index])); break;
        default: return;
      }
      e.preventDefault();
      tune(stationRow(stations[index]));
    });
  }

  // The knob follows a drag and lights the nearest tier. Only release goes to that tier.
  function setupKnob(knob) {
    var nav = knob.closest(".tiers");
    var links = nav.querySelectorAll(".tier a");
    var start, active, selected, dragged;
    function current() {
      return Array.from(links).findIndex(function (link) {
        return link.hasAttribute("aria-current");
      });
    }
    knob.addEventListener("pointerdown", function (e) {
      if (!e.isPrimary || e.button !== 0) return;
      start = e.clientY;
      selected = active = current();
      dragged = false;
      knob.setPointerCapture(e.pointerId);
    });
    knob.addEventListener("pointermove", function (e) {
      if (!knob.hasPointerCapture(e.pointerId)) return;
      var moved = e.clientY - start;
      if (!dragged) {
        if (Math.abs(moved) < 4) return; // an unsteady click
        dragged = true;
        start += 4 * Math.sign(moved);
        moved = e.clientY - start;
      }
      var at = Math.max(0, Math.min(links.length - 1, active + moved / 22));
      selected = Math.round(at);
      nav.classList.add("turning");
      nav.style.setProperty("--i", at + 1);
      links.forEach(function (link, index) {
        link.parentElement.classList.toggle("active", index === selected);
      });
    });
    knob.addEventListener("pointerup", function () {
      nav.classList.remove("turning");
      if (dragged) nav.style.setProperty("--i", selected + 1);
    });
    knob.addEventListener("pointercancel", function () {
      nav.classList.remove("turning");
      latchCurrent();
    });
    knob.addEventListener("click", function (e) {
      active = current();
      var index = e.detail && dragged ? selected : (active + 1) % links.length;
      if (index !== active) links[index].click();
    });
  }

  function tune(row) {
    var dial = document.querySelector("[data-dial]");
    if (!dial || !row || row === tuned) {
      return;
    }
    if (tuned) {
      tuned.classList.remove("tuned");
    }
    tuned = row;
    row.classList.add("tuned");
    dial.querySelectorAll(".station.tuned").forEach(function (s) {
      s.classList.remove("tuned");
    });
    var tick = dial.querySelector('.station[data-follow="' + row.id.replace("follow-", "") + '"]');
    if (tick) {
      tick.classList.add("tuned");
      // CSSOM writes are not inline style attributes, so the CSP allows them
      dial.style.setProperty("--needle", String(position(tick)));
    }
    var readout = dial.querySelector("[data-tuned]");
    var title = row.querySelector(".head .title");
    if (readout && title) {
      var name = document.createElement("span");
      name.textContent = title.textContent;
      name.dir = "auto";
      readout.replaceChildren(name);
      var age = row.querySelector(".head .age");
      if (age) {
        var when = document.createElement("span");
        when.className = "when";
        when.textContent = age.textContent;
        readout.appendChild(when);
      }
      if (tick) {
        var scale = dial.querySelector(".scale");
        scale.setAttribute("aria-valuenow", stations.indexOf(tick) + 1);
        scale.setAttribute("aria-valuetext", title.textContent + (age ? ", " + age.textContent : ""));
      }
      readout.className = "readout " + (row.querySelector(".head").className.match(/age-\w/) || [""])[0];
    }
  }

  // The tags stay where they were scrolled to. They move only to reveal a newly
  // selected tag that is out of view, such as one chosen from the keyboard.
  var currentTags = null;
  var tagScroll = 0;
  var shownTag = null;

  function setupTags() {
    var tags = document.querySelector(".tags");
    // Some pages hide the tags. Measuring them there would lose the scroll position.
    if (!tags || tags === currentTags || !tags.clientWidth) return;
    currentTags = tags;
    latchCurrent();
    tags.scrollLeft = tagScroll * tags.clientWidth;
    tags.addEventListener("scroll", function () {
      tagScroll = tags.scrollLeft / tags.clientWidth;
      updateTagPages();
    }, { passive: true });
    // The first measurement can come before the styles, and a resize changes what fits.
    new ResizeObserver(updateTagPages).observe(tags);
    document.querySelectorAll(".tag-pages button").forEach(function (button) {
      button.addEventListener("click", function () {
        tags.scrollBy({ left: Number(button.dataset.page) * tags.clientWidth });
      });
    });
    showActiveTag();
  }

  function showActiveTag() {
    var tag = document.querySelector(".tag.active");
    if (tag && tag.dataset.tag !== shownTag) {
      shownTag = tag.dataset.tag;
      var tags = tag.closest(".tags");
      var view = tags.getBoundingClientRect();
      var rect = tag.getBoundingClientRect();
      if (rect.left < view.left - 1) tags.scrollLeft += rect.left - view.left;
      else if (rect.right > view.right + 1) tags.scrollLeft += rect.right - view.right;
    }
    updateTagPages();
  }

  // The arrow keys dim at each end of the tags and light up towards a selected tag that is out of view.
  function updateTagPages() {
    var tags = document.querySelector(".tags");
    var tag = document.querySelector(".tag.active");
    document.querySelectorAll(".tag-pages button").forEach(function (button) {
      var back = button.dataset.page < 0;
      var left = back ? tags.scrollLeft : tags.scrollWidth - tags.clientWidth - tags.scrollLeft;
      var view = tags.getBoundingClientRect();
      var rect = tag && tag.getBoundingClientRect();
      button.setAttribute("aria-disabled", left < 2);
      button.classList.toggle("lit", !!rect && (back ? rect.right < view.left + 2 : rect.left > view.right - 2));
    });
  }

  // Switching tags, tiers or sorting replaces the list but keeps the panel's elements. Rebuilding
  // them would redraw the artwork, reset the needle and lose the tags' scroll position.
  var rebuilt = ".stations, .filter-toggle, #filter, .follows";

  // Says which element is which across two copies of the page. It must not depend on classes that
  // come and go, or the element is replaced and loses its listeners.
  function key(node) {
    if (node.nodeType !== 1) return node.nodeName;
    // htmx marks the clicked link with its own classes while it loads.
    var name = (node.getAttribute("class") || "").split(/\s+/).find(function (c) {
      return c && !c.startsWith("htmx-");
    });
    return node.id || node.dataset.tag || node.dataset.tier || node.dataset.page || node.nodeName + "." + (name || "");
  }

  function patch(node, next) {
    if (node.nodeType !== 1) {
      if (node.data !== next.data) node.data = next.data;
      return;
    }
    Array.from(node.attributes).forEach(function (attr) {
      // The needle and knob positions are inline styles set by this script.
      if (attr.name !== "style" && !next.hasAttribute(attr.name)) node.removeAttribute(attr.name);
    });
    Array.from(next.attributes).forEach(function (attr) {
      if (node.getAttribute(attr.name) !== attr.value) node.setAttribute(attr.name, attr.value);
    });
    var child = node.firstChild;
    Array.from(next.childNodes).forEach(function (to) {
      var match = child;
      while (match && key(match) !== key(to)) match = match.nextSibling;
      if (!match || (to.nodeType === 1 && to.matches(rebuilt))) {
        node.insertBefore(to, child);
        return;
      }
      while (child !== match) child = drop(child);
      child = match.nextSibling;
      patch(match, to);
    });
    while (child) child = drop(child);
    if (node.nodeName === "SELECT") node.selectedIndex = next.selectedIndex;
  }

  function drop(node) {
    var after = node.nextSibling;
    node.remove();
    return after;
  }

  htmx.defineExtension("keep-panel", {
    handleSwap: function (style, target, fragment) {
      var dial = document.querySelector("[data-dial]");
      if (target !== document.body || !dial || dial !== currentDial || !fragment.querySelector("[data-dial]")) return false;
      var paged = ".tag-pages";
      if (!document.querySelector(paged) !== !fragment.querySelector(paged)) return false;
      [".top", "main"].forEach(function (part) {
        var node = document.querySelector(part);
        patch(node, fragment.querySelector(part));
        htmx.process(node);
      });
      document.getElementById("notice").replaceChildren();
      latchCurrent();
      tuned = null;
      updateStations(dial);
      setupFilter(dial);
      showActiveTag();
      tuneNewest();
      return [];
    },
  });

  // htmx saves a page to history after a click has latched the next key, so going back
  // would show the wrong one. The links still say which page it is.
  function latchCurrent() {
    document.querySelectorAll(".tag, .tier").forEach(function (item) {
      item.classList.toggle("active", !!item.querySelector("a[aria-current]"));
    });
    var tiers = document.querySelector(".tiers");
    if (tiers) tiers.style.removeProperty("--i");
  }

  function tuneNewest() {
    tune(stations.length ? stationRow(stations[stations.length - 1]) : document.querySelector(".follows .follow:not([hidden])"));
  }

  // on load the needle sweeps from the left end to the newest station
  function powerOn() {
    setupTags();
    var dial = document.querySelector("[data-dial]");
    if (dial === currentDial) return;
    currentDial = dial;
    tuned = null;
    stations = [];
    if (!dial) return;
    setupScale(dial);
    setupFilter(dial);
    var knob = document.querySelector(".turn");
    if (knob) setupKnob(knob);
    dial.classList.add("sweep");
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        if (!dial.isConnected) return;
        if (!tuned) tuneNewest();
        setTimeout(function () {
          dial.classList.remove("sweep");
        }, 1300);
      });
    });
  }

  // Scrolling a station into view can fire mouseover on a different row
  // under a stationary pointer. Only deliberate movement should retune it.
  document.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || (!e.movementX && !e.movementY)) return;
    var row = e.target.closest && e.target.closest(".follows .follow");
    if (row) {
      tune(row);
    }
  });

  document.addEventListener("focusin", function (e) {
    var row = e.target.closest && e.target.closest(".follows .follow");
    if (row) {
      tune(row);
    }
  });

  // band keys and selector positions latch the moment they are pressed, before the page arrives
  document.addEventListener("click", function (e) {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) {
      return;
    }
    var link = e.target.closest && e.target.closest(".tag a, .tier a");
    if (!link) {
      return;
    }
    var item = link.parentElement;
    Array.prototype.forEach.call(item.parentElement.children, function (li) {
      li.classList.toggle("active", li === item);
    });
    var nav = item.closest(".tiers");
    if (nav) {
      nav.style.setProperty("--i", String(Array.prototype.indexOf.call(item.parentElement.children, item) + 1));
    }
  });

  // the "live" window lights while the event stream is connected; the root survives boosted swaps
  document.addEventListener("htmx:sseOpen", function () {
    document.documentElement.classList.add("on-air");
  });
  ["htmx:sseError", "htmx:sseClose"].forEach(function (name) {
    document.addEventListener(name, function () {
      document.documentElement.classList.remove("on-air");
    });
  });

  // power.js starts Receiver's switch-on animation. Moving to another page cuts it short,
  // or everything new on that page would play it again.
  function started() {
    document.documentElement.classList.remove("starting");
  }
  document.addEventListener("animationend", function (e) {
    if (e.animationName === "cabinet-lights") started();
  });
  document.addEventListener("htmx:beforeHistorySave", started);

  document.addEventListener("DOMContentLoaded", powerOn);
  document.addEventListener("htmx:afterSettle", powerOn);
  document.addEventListener("htmx:historyRestore", powerOn);
  if (document.readyState !== "loading") {
    powerOn();
  }
})();
