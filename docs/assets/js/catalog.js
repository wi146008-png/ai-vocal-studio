/**
 * Catalog & Track Detail Renderer (Reads docs/data/songs.json)
 */

async function fetchSongs() {
  const res = await fetch("data/songs.json");
  if (!res.ok) throw new Error("無法載入歌曲資料 songs.json");
  return await res.json();
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderCatalog(songs) {
  const grid = document.getElementById("track-grid");
  const filterContainer = document.getElementById("genre-filters");
  if (!grid) return;

  const genres = ["全部", ...new Set(songs.map((s) => s.genre).filter(Boolean))];
  let activeGenre = "全部";

  const drawCards = () => {
    const filtered =
      activeGenre === "全部" ? songs : songs.filter((s) => s.genre === activeGenre);

    grid.innerHTML = filtered
      .map(
        (track) => `
      <article class="track-card">
        <div class="track-cover-wrap">
          <a href="track.html?slug=${encodeURIComponent(track.slug)}">
            <img src="${escapeHtml(track.cover_url)}" alt="${escapeHtml(track.title)}" loading="lazy" />
          </a>
          <button class="play-fab" type="button" data-play-slug="${escapeHtml(track.slug)}" aria-label="播放 ${escapeHtml(track.title)}">▶</button>
        </div>
        <div class="track-body">
          <a href="track.html?slug=${encodeURIComponent(track.slug)}">
            <h3 class="track-title">${escapeHtml(track.title)}</h3>
          </a>
          <p class="track-subtitle">${escapeHtml(track.subtitle)}</p>
          <div class="track-meta-row">
            <span class="badge badge-accent">${escapeHtml(track.genre)}</span>
            <span class="badge">${escapeHtml(track.bpm)} BPM</span>
            <span class="badge">${escapeHtml(track.duration)}</span>
          </div>
        </div>
      </article>
    `
      )
      .join("");

    grid.querySelectorAll("[data-play-slug]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const slug = btn.getAttribute("data-play-slug");
        const found = songs.find((s) => s.slug === slug);
        if (found && window.MusicPlayer) {
          window.MusicPlayer.playTrack(found);
        }
      });
    });
  };

  if (filterContainer) {
    filterContainer.innerHTML = genres
      .map(
        (g) =>
          `<button class="filter-pill ${g === activeGenre ? "active" : ""}" type="button" data-genre="${escapeHtml(g)}">${escapeHtml(g)}</button>`
      )
      .join("");

    filterContainer.querySelectorAll("[data-genre]").forEach((pill) => {
      pill.addEventListener("click", () => {
        activeGenre = pill.getAttribute("data-genre");
        filterContainer
          .querySelectorAll(".filter-pill")
          .forEach((el) => el.classList.toggle("active", el === pill));
        drawCards();
      });
    });
  }

  drawCards();
}

function renderTrackDetail(songs) {
  const container = document.getElementById("track-detail");
  if (!container) return;

  const params = new URLSearchParams(window.location.search);
  const slug = params.get("slug");
  const track = songs.find((s) => s.slug === slug) || songs[0];

  if (!track) {
    container.innerHTML = `<div class="glass-panel"><p>找不到指定的歌曲。</p></div>`;
    return;
  }

  document.title = `${track.title} — AI Vocal Studio`;

  container.innerHTML = `
    <div class="track-detail-layout">
      <div class="glass-panel" style="padding:1rem;">
        <img src="${escapeHtml(track.cover_url)}" alt="${escapeHtml(track.title)}" style="width:100%;border-radius:var(--radius-md);display:block;" />
        <div style="margin-top:1rem;display:flex;flex-direction:column;gap:0.75rem;">
          <button id="detail-play-btn" class="btn-primary" type="button">▶ 立即播放</button>
          <a class="btn-secondary" href="${escapeHtml(track.audio_url)}" download>下載音檔</a>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:1.5rem;">
        <div class="glass-panel">
          <div style="display:flex;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.75rem;">
            <span class="badge badge-accent">${escapeHtml(track.genre)}</span>
            <span class="badge">${escapeHtml(track.voice_model)}</span>
            <span class="badge">${escapeHtml(track.bpm)} BPM</span>
            <span class="badge">${escapeHtml(track.created_at)}</span>
          </div>
          <h1 style="margin:0 0 0.5rem;font-size:2rem;">${escapeHtml(track.title)}</h1>
          <p style="margin:0 0 1rem;color:var(--text-secondary);">${escapeHtml(track.story || "")}</p>
          <p style="margin:0;font-size:0.86rem;color:var(--text-muted);">Suno Tags: <code class="code-inline">${escapeHtml(track.suno_tags)}</code></p>
        </div>

        <div>
          <h2 style="margin:0 0 0.75rem;font-size:1.25rem;">歌詞 Lyrics</h2>
          <div class="lyrics-box">${escapeHtml(track.lyrics || "（無歌詞）")}</div>
        </div>
      </div>
    </div>
  `;

  const playBtn = document.getElementById("detail-play-btn");
  if (playBtn) {
    playBtn.addEventListener("click", () => {
      window.MusicPlayer?.playTrack(track);
    });
  }
}

(async () => {
  try {
    const songs = await fetchSongs();
    renderCatalog(songs);
    renderTrackDetail(songs);
  } catch (err) {
    console.error(err);
  }
})();
