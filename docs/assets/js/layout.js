/**
 * Shared Layout & Persistent Audio Player (Governed by AGENTS.md)
 * Auto-renders #site-header, #site-footer, and sticky bottom audio player.
 */

const currentSlug = document.body.dataset.page || "index";

async function loadPages() {
  try {
    const res = await fetch("data/pages.json");
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

function renderHeader(pages) {
  const header = document.getElementById("site-header");
  if (!header) return;

  const navItems = pages
    .filter((p) => p.show_in_nav !== false)
    .map((p) => {
      const active = p.slug === currentSlug ? "active" : "";
      return `<a class="nav-link ${active}" href="${p.href}">${p.nav_label}</a>`;
    })
    .join("");

  header.innerHTML = `
    <div class="container nav-inner">
      <a class="brand" href="index.html">
        <span class="brand-dot" aria-hidden="true"></span>
        <span>AI Vocal Studio</span>
      </a>
      <nav class="nav-links" aria-label="主導覽列">
        ${navItems}
      </nav>
    </div>
  `;
}

function renderFooter() {
  const footer = document.getElementById("site-footer");
  if (!footer) return;
  footer.innerHTML = `
    <div class="container" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:1rem;">
      <span>AI Vocal Studio · Gemini Multi-Agent + Suno API + Seed-VC Pipeline</span>
      <span>Governed by <code class="code-inline">AGENTS.md</code></span>
    </div>
  `;
}

function createPlayerBar() {
  const bar = document.createElement("aside");
  bar.className = "player-bar";
  bar.setAttribute("aria-label", "音樂播放器");
  bar.innerHTML = `
    <div class="container player-inner">
      <div class="player-now">
        <img id="player-cover" class="player-thumb" src="assets/covers/stay-until-sunset.png" alt="Cover" />
        <div class="player-text">
          <div id="player-title" class="player-title">選擇一首歌曲開始播放</div>
          <div id="player-artist" class="player-artist">AI Vocal Studio</div>
        </div>
      </div>
      <div class="player-controls">
        <button id="player-toggle" class="btn-primary" style="padding:0.5rem 1rem;" type="button">▶</button>
        <input id="player-seek" class="player-seek" type="range" min="0" max="100" value="0" aria-label="播放進度" />
      </div>
      <div id="player-time" class="player-time">00:00 / 00:00</div>
    </div>
    <audio id="global-audio" preload="metadata"></audio>
  `;
  document.body.appendChild(bar);

  const audio = document.getElementById("global-audio");
  const toggleBtn = document.getElementById("player-toggle");
  const seekBar = document.getElementById("player-seek");
  const timeEl = document.getElementById("player-time");
  const titleEl = document.getElementById("player-title");
  const artistEl = document.getElementById("player-artist");
  const coverEl = document.getElementById("player-cover");

  const fmt = (sec) => {
    if (!Number.isFinite(sec)) return "00:00";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  };

  const syncPlayBtn = () => {
    toggleBtn.textContent = audio.paused ? "▶" : "❚❚";
  };

  toggleBtn.addEventListener("click", () => {
    if (!audio.src) return;
    if (audio.paused) audio.play();
    else audio.pause();
  });

  audio.addEventListener("play", syncPlayBtn);
  audio.addEventListener("pause", syncPlayBtn);
  audio.addEventListener("ended", syncPlayBtn);

  audio.addEventListener("timeupdate", () => {
    const cur = audio.currentTime || 0;
    const dur = audio.duration || 0;
    seekBar.value = dur ? String((cur / dur) * 100) : "0";
    timeEl.textContent = `${fmt(cur)} / ${fmt(dur)}`;
  });

  seekBar.addEventListener("input", () => {
    if (!audio.duration) return;
    audio.currentTime = (Number(seekBar.value) / 100) * audio.duration;
  });

  window.MusicPlayer = {
    playTrack(track) {
      if (!track) return;
      audio.src = track.audio_url;
      titleEl.textContent = track.title;
      artistEl.textContent = track.subtitle || track.voice_model || "AI Vocal Studio";
      coverEl.src = track.cover_url;
      audio.play().catch(() => {});
    },
  };
}

(async () => {
  const pages = await loadPages();
  renderHeader(pages);
  renderFooter();
  createPlayerBar();
})();
