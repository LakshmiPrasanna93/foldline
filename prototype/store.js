/* User decisions on top of the engine. Only Save keeps content (B5, B6). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.FoldlineStore = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  const EMPTY = () => ({ feedback: {}, done: {}, saved: {}, resolved: {}, topics: {} });

  function createStore(F, mailbox, profile, initial) {
    const state = Object.assign(EMPTY(), initial || {});

    function raw(run) {
      const seen = run > 1 ? raw(run - 1).seen : [];
      return F.runBriefing(mailbox.list(run), profile, { seen, weights: F.weights(profile, state.feedback, run) });
    }
    function briefing(run) {
      const r = raw(run);
      const opened = r.more.filter(m => state.resolved[m.id] === 'card');
      r.more = r.more.filter(m => state.resolved[m.id] !== 'card'); r.cards = r.cards.concat(opened); r.counts.more = r.more.length;
      const promoted = r.unsure.filter(u => state.resolved[u.id] === 'card');
      const rejected = r.unsure.filter(u => state.resolved[u.id] === 'rejected');
      r.unsure = r.unsure.filter(u => !state.resolved[u.id]);
      r.cards = r.cards.concat(promoted.map(u => Object.assign({ promoted: true, score: r.weights[u.topic] }, u)));
      r.cards.forEach(c => { c.topic = state.topics[c.id] || c.topic; });
      rejected.forEach(u => r.audit.push({ id: u.id, outcome: 'rejected', note: 'unsure, rejected by you' }));
      r.counts.cards = r.cards.length; r.counts.unsure = r.unsure.length; r.counts.rejected = rejected.length;
      r.reconciled = Object.values(r.counts).reduce((a, b) => a + b, 0) === r.processed;
      return r;
    }
    const card = (run, id) => briefing(run).cards.find(c => c.id === id);
    const toggle = (map, id, value) => { if (map[id]) delete map[id]; else map[id] = value; return !!map[id]; };

    return {
      state, briefing,
      source(id) {
        const mail = mailbox.get(id.split('.')[0]);
        return mail && (F.split(mail).find(s => s.id === id) || mail);
      },
      done: (run, id) => toggle(state.done, id, true),
      save(run, id) { const c = card(run, id); return toggle(state.saved, id, { topic: c.topic, headline: c.headline, why: c.why }); },
      changeTopic(id, topic) { state.topics[id] = topic; if (state.feedback[id]) state.feedback[id].topic = topic; if (state.saved[id]) state.saved[id].topic = topic; },
      feedback(run, id, value) {
        const cur = state.feedback[id];
        if (cur && cur.value === value) { delete state.feedback[id]; return false; }
        state.feedback[id] = { run, topic: card(run, id).topic, value }; return true;
      },
      resolve(run, id, how) { state.resolved[id] = how; },
      reset() { Object.assign(state, EMPTY()); }
    };
  }
  return { createStore };
});
