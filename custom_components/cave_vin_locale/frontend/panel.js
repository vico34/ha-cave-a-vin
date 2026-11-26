const el = (tag, text) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
};
class CaveAVinPanel extends HTMLElement {
  set hass(value) {
    this._hass = value;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: 'open' });
      this.build();
      this.run(() => this.refresh());
    }
    this.updateHardware();
  }
  api(action, fields = {}) {
    return this._hass.callWS({ type: `cave_vin_locale/${action}`, ...fields });
  }
  async run(action) {
    if (this.busy) return;
    this.busy = true;
    this.message.textContent = '';
    try { await action(); }
    catch (error) { this.message.textContent = error?.message || 'Action impossible.'; }
    finally { this.busy = false; }
  }
  button(label, action) {
    const button = el('button', label);
    button.type = 'button';
    button.onclick = () => this.run(action);
    return button;
  }
  build() {
    const css = el('style', `:host{display:block;color:var(--primary-text-color);font:inherit}main{max-width:900px;margin:auto;padding:16px;box-sizing:border-box}section{border:1px solid var(--divider-color,#888);border-radius:12px;padding:14px;margin:12px 0}h1,h2,h3{margin:0 0 10px}.row,form{display:flex;flex-wrap:wrap;gap:10px;align-items:end}label{display:grid;gap:4px;margin:3px 0}button,input{font:inherit;color:inherit;background:var(--card-background-color,transparent);border:1px solid var(--divider-color,#888);border-radius:7px;padding:8px}button:not(:disabled){cursor:pointer}li{margin:8px 0}summary{cursor:pointer}p[role=status]{min-height:1.4em}`);
    const main = el('main');
    this.message = el('p'); this.message.setAttribute('role', 'status');
    this.hardware = el('section');
    this.hardware.append(el('h2', 'Conditions de la cave'));
    this.readings = el('p'); this.hardware.append(this.readings);
    this.lightOn = this.button('Allumer', () => this.setLight('turn_on'));
    this.lightOff = this.button('Éteindre', () => this.setLight('turn_off'));
    this.hardware.append(this.lightOn, ' ', this.lightOff);
    const add = el('section'); add.append(el('h2', 'Nouvelle référence'));
    const form = el('form'); this.inputs = {};
    for (const [key, label, min, max] of [
      ['name', 'Cuvée'], ['producer', 'Domaine'], ['region', 'Région / appellation'],
      ['vintage', 'Millésime', 1900, 2100], ['location', 'Emplacement'], ['barcode', 'Code-barres'],
      ['quantity', 'Quantité initiale', 1, 10000],
    ]) {
      const input = el('input'); this.inputs[key] = input;
      const wrap = el('label', label); wrap.append(input); form.append(wrap);
      if (min !== undefined) { input.type = 'number'; input.min = min; input.max = max; }
      else { input.maxLength = 200; }
      if (key === 'barcode') { input.inputMode = 'numeric'; input.pattern = '[0-9]{8}|[0-9]{12,14}'; }
    }
    this.inputs.name.required = true; this.inputs.quantity.required = true; this.inputs.quantity.defaultValue = '1';
    form.append(this.button('Rechercher le code-barres', async () => {
      const barcode = this.inputs.barcode.value.trim();
      if (!barcode || !this.inputs.barcode.reportValidity()) throw new Error('Indique un code-barres valide.');
      const match = await this.api('lookup', { barcode });
      if (!match) { this.message.textContent = 'Référence introuvable. Tu peux la saisir manuellement.'; return; }
      this.inputs.name.value ||= match.name;
      this.inputs.producer.value ||= match.producer;
      this.message.textContent = 'Suggestion Open Food Facts : vérifie le domaine et le millésime sur l’étiquette.';
    }));
    const submit = el('button', 'Créer la fiche'); submit.type = 'submit'; form.append(submit);
    form.onsubmit = (event) => {
      event.preventDefault();
      this.run(async () => {
        const fields = {};
        for (const [key, input] of Object.entries(this.inputs)) {
          if (input.value.trim()) fields[key] = input.type === 'number' ? input.valueAsNumber : input.value.trim();
        }
        await this.api('add', fields);
        form.reset(); await this.refresh();
      });
    };
    add.append(form);
    this.stock = el('section'); this.history = el('section');
    main.append(el('h1', 'Cave à vin'), this.button('Actualiser', () => this.refresh()), this.message, this.hardware, add, this.stock, this.history);
    this.shadowRoot.append(css, main);
  }
  updateHardware() {
    if (!this.readings) return;
    const { temperature, humidity, light } = this.data?.entities || {};
    const read = (id) => {
      const state = this._hass.states[id];
      if (!id) return 'non configuré';
      if (!state || ['unavailable', 'unknown'].includes(state.state)) return 'indisponible';
      return [state.state, state.attributes.unit_of_measurement].filter(Boolean).join(' ');
    };
    this.readings.textContent = `Température : ${read(temperature)} · Humidité : ${read(humidity)} · Éclairage : ${read(light)}`;
    const state = this._hass.states[light]?.state;
    this.lightOn.disabled = state !== 'off'; this.lightOff.disabled = state !== 'on';
  }
  async setLight(action) {
    const entity_id = this.data?.entities.light;
    if (!/^(light|switch)\.[a-z0-9_]+$/.test(entity_id || '')) return;
    await this._hass.callService(entity_id.split('.')[0], action, {}, { entity_id });
  }
  async refresh() {
    this.data = await this.api('get'); this.updateHardware();
    const { wines, movements } = this.data;
    const total = wines.reduce((sum, wine) => sum + wine.quantity, 0);
    this.stock.replaceChildren(el('h2', `Stock · ${total} bouteille(s)`));
    if (!wines.length) this.stock.append(el('p', 'Aucune référence.'));
    for (const wine of wines) {
      const item = el('section');
      item.append(el('h3', `${wine.name} · ${wine.quantity}`));
      item.append(el('p', [wine.producer, wine.region, wine.vintage, wine.location, wine.barcode].filter(Boolean).join(' · ')));
      const row = el('div'); row.className = 'row';
      const count = el('input'); count.type = 'number'; count.min = 1; count.max = 10000; count.value = 1; count.required = true;
      const note = el('input'); note.type = 'text'; note.maxLength = 200; note.placeholder = 'Note facultative';
      const label = el('label', 'Bouteilles'); label.append(count);
      const movement = (sign) => async () => {
        if (!count.reportValidity()) return;
        await this.api('move', { wine_id: wine.id, delta: sign * count.valueAsNumber, note: note.value });
        await this.refresh();
      };
      const out = this.button('Sortie', movement(-1)); out.disabled = !wine.quantity;
      row.append(label, note, this.button('Entrée', movement(1)), out); item.append(row); this.stock.append(item);
    }
    const names = new Map(wines.map((wine) => [wine.id, wine.name]));
    this.history.replaceChildren(el('h2', 'Historique'));
    const list = el('ul');
    for (const movement of movements.slice().reverse()) {
      const date = new Date(movement.date).toLocaleString('fr-FR');
      list.append(el('li', `${date} · ${names.get(movement.wine_id) || 'Vin'} · ${movement.delta > 0 ? '+' : ''}${movement.delta}${movement.note ? ` · ${movement.note}` : ''}`));
    }
    this.history.append(list);
  }
}
if (!customElements.get('cave-a-vin-panel')) customElements.define('cave-a-vin-panel', CaveAVinPanel);
