'use strict';

const $ = (selector) => document.querySelector(selector);
const PIECES = {
  K: '♔', Q: '♕', R: '♖', B: '♗', N: '♘', P: '♙',
  k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟︎'
};
const PROMOTIONS = ['q', 'r', 'b', 'n'];
const PROMOTION_NAMES = { q: 'Queen', r: 'Rook', b: 'Bishop', n: 'Knight' };
const state = {
  sessionId: null, game: null, selected: null, legal: [], flipped: false,
  pendingPromotion: null, busy: false, theme: 'dark', orientationSession: null
};

function setNotice(message, type = 'info') {
  const notice = $('#notice');
  notice.textContent = message;
  notice.dataset.type = type;
  notice.hidden = !message;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) }
  });
  let payload;
  try { payload = await response.json(); } catch { payload = {}; }
  if (!response.ok) throw new Error(payload.detail || `Request failed (${response.status}).`);
  return payload;
}

function parseFen(fen) {
  const rows = fen.split(' ')[0].split('/');
  return rows.map((row) => {
    const expanded = [];
    for (const token of row) {
      if (/^[1-8]$/.test(token)) {
        for (let i = 0; i < Number(token); i += 1) expanded.push('.');
      } else expanded.push(token);
    }
    return expanded;
  });
}

function squareName(file, rank) { return `${'abcdefgh'[file]}${rank}`; }
function pieceColor(piece) {
  if (piece === '.') return null;
  return piece === piece.toUpperCase() ? 'white' : 'black';
}

function renderBoard() {
  const board = $('#chessboard');
  board.replaceChildren();
  if (!state.game) return;
  const matrix = parseFen(state.game.fen);
  const legal = state.legal;
  const lastMove = state.game.moves.length ? state.game.moves[state.game.moves.length - 1].uci : null;
  // Normal: a8 is top-left and h1 is bottom-right. Black orientation rotates 180°.
  const files = state.flipped ? [...Array(8).keys()].reverse() : [...Array(8).keys()];
  const ranks = state.flipped ? [...Array(8).keys()].reverse() : [...Array(8).keys()];

  for (const rowIndex of ranks) {
    for (const fileIndex of files) {
      const rank = 8 - rowIndex;
      const square = squareName(fileIndex, rank);
      const piece = matrix[rowIndex][fileIndex];
      const button = document.createElement('button');
      button.type = 'button';
      button.className = `square ${(fileIndex + rank) % 2 === 0 ? 'light' : 'dark'}`;
      button.dataset.square = square;
      button.setAttribute('role', 'gridcell');
      button.setAttribute('aria-label', `${square}${piece === '.' ? ', empty' : `, ${pieceColor(piece)} ${pieceName(piece)}`}`);
      if (state.selected === square) button.classList.add('selected');
      if (lastMove && (lastMove.slice(0, 2) === square || lastMove.slice(2, 4) === square)) button.classList.add('last-move');
      const targets = legal.filter((move) => move.slice(0, 2) === state.selected && move.slice(2, 4) === square);
      if (targets.length) button.classList.add(piece === '.' ? 'legal-empty' : 'legal-capture');
      if (piece !== '.') {
        const glyph = document.createElement('span');
        glyph.className = `piece ${pieceColor(piece) === 'white' ? 'piece-white' : 'piece-black'}`;
        glyph.textContent = PIECES[piece];
        glyph.draggable = pieceColor(piece) === state.game.human_color && state.game.turn === state.game.human_color && !state.game.is_over && state.game.engine_ready;
        glyph.addEventListener('dragstart', (event) => {
          if (state.busy || !glyph.draggable) { event.preventDefault(); return; }
          state.selected = square;
          event.dataTransfer.setData('text/plain', square);
          event.dataTransfer.effectAllowed = 'move';
          button.classList.add('selected');
        });
        button.append(glyph);
      }
      if (fileIndex === (state.flipped ? 7 : 0)) {
        const rankLabel = document.createElement('span');
        rankLabel.className = 'coordinate rank-coordinate';
        rankLabel.textContent = String(rank);
        button.append(rankLabel);
      }
      if (rowIndex === (state.flipped ? 0 : 7)) {
        const fileLabel = document.createElement('span');
        fileLabel.className = 'coordinate file-coordinate';
        fileLabel.textContent = 'abcdefgh'[fileIndex];
        button.append(fileLabel);
      }
      button.addEventListener('click', () => onSquareClick(square));
      button.addEventListener('dragover', (event) => event.preventDefault());
      button.addEventListener('drop', (event) => {
        event.preventDefault();
        const from = event.dataTransfer.getData('text/plain');
        if (from) attemptFromTo(from, square);
      });
      board.append(button);
    }
  }
}

function pieceName(piece) {
  return ({ p: 'pawn', n: 'knight', b: 'bishop', r: 'rook', q: 'queen', k: 'king' })[piece.toLowerCase()];
}

function onSquareClick(square) {
  if (!state.game || state.busy || state.game.is_over || !state.game.engine_ready || state.game.turn !== state.game.human_color) return;
  const piece = pieceAt(square);
  if (state.selected) {
    const from = state.selected;
    const candidates = state.legal.filter((move) => move.slice(0, 2) === from && move.slice(2, 4) === square);
    if (candidates.length) { attemptFromTo(from, square); return; }
  }
  if (piece !== '.' && pieceColor(piece) === state.game.human_color) {
    state.selected = state.selected === square ? null : square;
    renderBoard();
  } else {
    state.selected = null;
    renderBoard();
  }
}

function attemptFromTo(from, to) {
  const candidates = state.legal.filter((move) => move.slice(0, 2) === from && move.slice(2, 4) === to);
  if (candidates.length > 1) showPromotion(candidates);
  else if (candidates.length === 1) attemptMove(candidates[0]);
}

function pieceAt(square) {
  const row = 8 - Number(square[1]);
  const col = 'abcdefgh'.indexOf(square[0]);
  return parseFen(state.game.fen)[row][col];
}

function showPromotion(moves) {
  state.pendingPromotion = moves;
  const holder = $('#promotion-options');
  holder.replaceChildren();
  for (const move of moves) {
    const kind = move.slice(4);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'promotion-choice';
    const glyph = document.createElement('span');
    const white = state.game.human_color === 'white';
    glyph.textContent = PIECES[white ? kind.toUpperCase() : kind];
    const label = document.createElement('small');
    label.textContent = PROMOTION_NAMES[kind];
    button.append(glyph, label);
    button.addEventListener('click', () => {
      $('#promotion-dialog').close();
      attemptMove(move);
    });
    holder.append(button);
  }
  $('#promotion-dialog').showModal();
}

async function attemptMove(uci) {
  if (!state.sessionId || state.busy || !state.game?.engine_ready) return;
  state.selected = null;
  renderBoard();
  await withBusy(async () => {
    const game = await api('/api/move', { method: 'POST', body: JSON.stringify({ session_id: state.sessionId, uci }) });
    acceptGame(game);
    setNotice('Move submitted. The position has been updated.', 'success');
    if (game.saved) { await refreshGames(); await refreshRecommendations(); }
  });
}

function acceptGame(game) {
  if (state.orientationSession !== game.session_id) {
    state.flipped = game.human_color === 'black';
    state.orientationSession = game.session_id;
  }
  state.game = game;
  state.sessionId = game.session_id;
  state.legal = game.legal_moves || [];
  state.selected = null;
  sessionStorage.setItem('boardwise-session', state.sessionId);
  renderAll();
}

async function withBusy(task) {
  state.busy = true;
  updateControls();
  try { await task(); }
  catch (error) { setNotice(error.message, 'error'); if (/stockfish|engine|503/i.test(error.message)) await checkHealth(); }
  finally { state.busy = false; updateControls(); }
}

async function startGame() {
  const color = $('#player-color').value;
  await withBusy(async () => {
    const game = await api('/api/new-game', { method: 'POST', body: JSON.stringify({ human_color: color }) });
    acceptGame(game);
    setNotice(`New game started. You are playing ${color}.`, 'success');
    $('#analyze-position').disabled = false;
  });
}

async function undoMove() {
  if (!state.sessionId) return;
  await withBusy(async () => {
    const game = await api('/api/undo', { method: 'POST', body: JSON.stringify({ session_id: state.sessionId }) });
    acceptGame(game); await refreshGames(); await refreshRecommendations();
  });
}

async function claimDraw() {
  if (!state.sessionId) return;
  await withBusy(async () => {
    acceptGame(await api('/api/claim-draw', { method: 'POST', body: JSON.stringify({ session_id: state.sessionId }) }));
    setNotice('Draw claim accepted.', 'success');
    await refreshGames(); await refreshRecommendations();
  });
}

async function analyzePosition() {
  if (!state.sessionId) return;
  await withBusy(async () => {
    const result = await api('/api/analyze', { method: 'POST', body: JSON.stringify({ session_id: state.sessionId }) });
    renderAnalysisLines(result.lines || []);
    setNotice('Multi-line engine analysis completed.', 'success');
  });
}

function renderAnalysisLines(lines) {
  const holder = $('#analysis-lines');
  holder.replaceChildren();
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    const row = document.createElement('div');
    row.className = 'analysis-line';
    const label = document.createElement('span');
    label.textContent = `Line ${index + 1}`;
    const score = document.createElement('strong');
    score.textContent = formatScore(line);
    const moves = document.createElement('small');
    moves.textContent = (line.principal_variation || []).join(' · ');
    row.append(label, score, moves);
    holder.append(row);
  }
  holder.hidden = lines.length === 0;
}

function formatScore(analysis) {
  if (!analysis) return '—';
  if (analysis.mate !== null && analysis.mate !== undefined) return `${analysis.mate > 0 ? '+' : analysis.mate < 0 ? '−' : ''}M${Math.abs(analysis.mate)}`;
  const cp = analysis.score_cp;
  if (cp === null || cp === undefined) return '—';
  const points = cp / 100;
  return `${points > 0 ? '+' : ''}${points.toFixed(2)}`;
}

function renderAll() {
  renderBoard();
  renderStats();
  renderMoves();
  renderAnalysis();
  renderOpening();
  renderReview();
  updateControls();
}

function renderStats() {
  const game = state.game;
  if (!game) return;
  $('#stat-opening').textContent = game.opening.name;
  $('#stat-eco').textContent = game.opening.eco === '—' ? 'Opening not classified yet' : `ECO ${game.opening.eco}`;
  $('#stat-side').textContent = game.human_color === 'white' ? 'White' : 'Black';
  $('#stat-turn').textContent = game.is_over ? 'Game completed' : `${game.turn === game.human_color ? 'Your' : 'Engine'} turn`;
  $('#stat-moves').textContent = String(Math.ceil(game.moves.length / 2));
  $('#stat-review').textContent = game.last_review?.label || '—';
  $('#stat-loss').textContent = game.last_review?.centipawn_loss == null ? 'Awaiting engine review' : `${game.last_review.centipawn_loss} cp loss`;
  $('#position-status').textContent = game.is_over ? `${game.result} · ${game.termination}` : (game.is_check ? 'Check' : 'Live position');
  $('#turn-label').textContent = game.is_over ? `${game.result} · ${game.termination}` : `${game.turn === 'white' ? 'White' : 'Black'} to move`;
  $('#turn-dot').className = `turn-dot ${game.turn}`;
}

function renderAnalysis() {
  const analysis = state.game?.evaluation;
  $('#score-value').textContent = formatScore(analysis);
  $('#analysis-depth').textContent = `Depth ${analysis?.depth ?? '—'}`;
  $('#analysis-summary').textContent = analysis ? 'Evaluation from White’s perspective. Positive values favor White.' : 'Start a game to see live evaluation and the engine’s preferred continuation.';
  $('#principal-variation').textContent = analysis?.principal_variation?.join(' · ') || 'No line available yet.';
  const score = analysis?.score_cp ?? 0;
  const whitePercent = Math.max(4, Math.min(96, 50 + score / 30));
  $('#eval-white-fill').style.height = `${whitePercent}%`;
  if (analysis?.mate !== null && analysis?.mate !== undefined) {
    $('#eval-white').textContent = analysis.mate > 0 ? `M${analysis.mate}` : '—';
    $('#eval-black').textContent = analysis.mate < 0 ? `M${Math.abs(analysis.mate)}` : '—';
  } else {
    $('#eval-white').textContent = score > 0 ? `+${(score / 100).toFixed(1)}` : (score / 100).toFixed(1);
    const blackScore = -score / 100;
    $('#eval-black').textContent = `${blackScore > 0 ? '+' : ''}${blackScore.toFixed(1)}`;
  }
}

function renderOpening() {
  const opening = state.game?.opening;
  if (!opening) return;
  $('#opening-name').textContent = opening.name;
  const baseDescription = opening.eco === '—'
    ? 'Continue developing your pieces. The opening explorer recognizes a curated set of common opening families.'
    : `The current move sequence matches the ${opening.name}. Recognition uses the longest known move prefix.`;
  const ml = state.game.ml_opening_prediction;
  $('#opening-description').textContent = ml ? `${baseDescription} Optional model suggestion: ${ml.label}.` : baseDescription;
  $('#opening-eco').textContent = `ECO ${opening.eco}`;
  $('#opening-plies').textContent = `${opening.matched_plies || 0} matched plies`;
}

function renderReview() {
  const review = state.game?.last_review;
  const holder = $('#review-result');
  holder.replaceChildren();
  const mark = document.createElement('span');
  mark.className = `review-mark ${review ? review.label.toLowerCase() : ''}`;
  mark.textContent = review ? review.label.slice(0, 1) : '—';
  const text = document.createElement('div');
  const title = document.createElement('strong');
  title.textContent = review ? review.label : 'No move reviewed';
  const detail = document.createElement('small');
  detail.textContent = review ? 'Compared with the engine’s preferred move.' : 'Analysis appears after your move.';
  text.append(title, detail);
  holder.append(mark, text);
  const info = $('#review-details');
  info.replaceChildren();
  const items = [
    ['Centipawn loss', review?.centipawn_loss == null ? '—' : `${review.centipawn_loss} cp`],
    ['Suggested move', review?.best_move || '—'],
    ['Optional model signal', review?.ml_prediction ? `${review.ml_prediction.label}` : 'Not trained / disabled']
  ];
  for (const [labelText, valueText] of items) {
    const row = document.createElement('div');
    const label = document.createElement('span'); label.textContent = labelText;
    const value = document.createElement('strong'); value.textContent = valueText;
    row.append(label, value); info.append(row);
  }
}

function renderMoves() {
  const holder = $('#move-list');
  holder.replaceChildren();
  const moves = state.game?.moves || [];
  $('#move-count').textContent = `${moves.length} PLIES`;
  if (!moves.length) {
    const empty = document.createElement('div'); empty.className = 'empty-state';
    empty.textContent = 'Your game will appear here once the first move is played.'; holder.append(empty); return;
  }
  for (let index = 0; index < moves.length; index += 2) {
    const row = document.createElement('div'); row.className = 'move-row';
    const number = document.createElement('span'); number.className = 'move-number'; number.textContent = `${Math.floor(index / 2) + 1}.`;
    const white = document.createElement('span'); white.className = 'move-san'; white.textContent = moves[index]?.san || '—';
    const black = document.createElement('span'); black.className = 'move-san'; black.textContent = moves[index + 1]?.san || '…';
    row.append(number, white, black); holder.append(row);
  }
  holder.scrollTop = holder.scrollHeight;
}

async function refreshGames() {
  try {
    const data = await api('/api/games');
    const holder = $('#game-archive'); holder.replaceChildren();
    if (!data.games.length) {
      const empty = document.createElement('div'); empty.className = 'empty-state'; empty.textContent = 'No completed games saved yet.'; holder.append(empty); return;
    }
    for (const game of data.games) {
      const row = document.createElement('div'); row.className = 'archive-row';
      const details = document.createElement('div');
      const title = document.createElement('strong'); title.textContent = `${game.white} vs ${game.black}`;
      const subtitle = document.createElement('small'); subtitle.textContent = `${game.date} · ${game.plies} plies`;
      details.append(title, subtitle);
      const actions = document.createElement('div'); actions.className = 'archive-actions';
      const result = document.createElement('span'); result.className = 'archive-result'; result.textContent = game.result;
      const exportLink = document.createElement('a'); exportLink.className = 'archive-export';
      exportLink.href = `/api/games/${encodeURIComponent(game.id)}`; exportLink.textContent = 'PGN'; exportLink.setAttribute('download', `${game.id}.pgn`);
      actions.append(result, exportLink); row.append(details, actions); holder.append(row);
    }
  } catch (error) { setNotice(error.message, 'error'); }
}

async function refreshRecommendations() {
  try {
    const data = await api('/api/recommendations');
    $('#study-message').textContent = data.message;
    const holder = $('#study-list'); holder.replaceChildren();
    if (!data.recommendations.length) {
      const empty = document.createElement('div'); empty.className = 'empty-state';
      empty.textContent = `${data.completed_games || 0} completed games counted. Add more varied games to unlock recommendations.`;
      holder.append(empty); return;
    }
    for (const item of data.recommendations) {
      const row = document.createElement('div'); row.className = 'study-row';
      const label = document.createElement('strong'); label.textContent = item.opening;
      const detail = document.createElement('small'); detail.textContent = `${item.games} games · ${item.score_rate}% score`;
      const priority = document.createElement('span'); priority.textContent = `${item.study_priority}% focus`;
      row.append(label, detail, priority); holder.append(row);
    }
  } catch (error) { setNotice(error.message, 'error'); }
}

function updateControls() {
  const game = state.game;
  const hasGame = Boolean(game);
  $('#new-game').disabled = state.busy;
  $('#undo-move').disabled = state.busy || !game?.can_undo;
  $('#claim-draw').disabled = state.busy || !game?.can_claim_draw;
  $('#analyze-position').disabled = state.busy || !hasGame || !game.engine_ready;
  $('#player-color').disabled = state.busy;
  $('#flip-board').disabled = !hasGame;
  if (game) {
    const humanTurn = game.turn === game.human_color;
    $('#turn-label').textContent = game.is_over ? `${game.result} · ${game.termination}` : (humanTurn ? 'Your turn' : 'Stockfish thinking');
  }
}

async function checkHealth() {
  try {
    const health = await api('/api/health');
    const holder = $('#engine-status');
    holder.classList.toggle('offline', !health.engine_ready);
    holder.replaceChildren();
    const dot = document.createElement('span'); dot.className = 'status-dot';
    const text = document.createElement('span'); text.textContent = health.engine_ready ? 'Stockfish connected' : 'Engine not configured';
    holder.append(dot, text);
    if (state.game) {
      state.game.engine_ready = health.engine_ready;
      renderBoard();
      updateControls();
    }
    if (!health.engine_ready) setNotice(health.engine_error || 'Install Stockfish and configure STOCKFISH_PATH to start playing.', 'warning');
  } catch (error) { setNotice(`Backend connection failed: ${error.message}`, 'error'); }
}

function applyTheme() {
  document.documentElement.dataset.theme = state.theme;
  sessionStorage.setItem('boardwise-theme', state.theme);
  $('#theme-toggle').textContent = state.theme === 'dark' ? '◐' : '◑';
}

function bindEvents() {
  $('#new-game').addEventListener('click', startGame);
  $('#undo-move').addEventListener('click', undoMove);
  $('#claim-draw').addEventListener('click', claimDraw);
  $('#analyze-position').addEventListener('click', analyzePosition);
  $('#flip-board').addEventListener('click', () => { state.flipped = !state.flipped; renderBoard(); });
  $('#refresh-games').addEventListener('click', refreshGames);
  $('#theme-toggle').addEventListener('click', () => { state.theme = state.theme === 'dark' ? 'light' : 'dark'; applyTheme(); });
  $('#promotion-dialog').addEventListener('close', () => { state.pendingPromotion = null; state.selected = null; renderBoard(); });
}

function renderStartingBoard() {
  // A purely presentational initial position; legal moves remain server-authoritative.
  const startFen = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
  const demo = { fen: startFen, moves: [], human_color: 'white', turn: 'white', is_over: false };
  state.game = demo; state.legal = []; renderBoard(); state.game = null;
}

async function restoreSession() {
  const id = sessionStorage.getItem('boardwise-session');
  if (!id) return;
  try { acceptGame(await api(`/api/state?session_id=${encodeURIComponent(id)}`)); }
  catch { sessionStorage.removeItem('boardwise-session'); }
}

async function init() {
  bindEvents();
  state.theme = sessionStorage.getItem('boardwise-theme') || 'dark';
  applyTheme();
  renderStartingBoard();
  await checkHealth();
  await restoreSession();
  await refreshGames();
  await refreshRecommendations();
}

init();
