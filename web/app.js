let incomeItems = [];
let debtItems = [];

function init() {
  const occSelect = document.getElementById('occupation');
  Object.keys(BLS_OCCUPATIONS).forEach(occ => {
    const opt = document.createElement('option');
    opt.value = occ;
    opt.textContent = occ;
    occSelect.appendChild(opt);
  });

  const locSelect = document.getElementById('location');
  Object.keys(ACS_LOCATIONS).forEach(loc => {
    const opt = document.createElement('option');
    opt.value = loc;
    opt.textContent = loc;
    locSelect.appendChild(opt);
  });

  loadPreset('dev');
}

function loadPreset(name) {
  if (name === 'dev') {
    document.getElementById('occupation').value = 'Software Developer';
    document.getElementById('location').value = 'Austin, TX';
    incomeItems = [
      { type: 'base', amount: 120000, frequency: 'annual', hoursPerWeek: 40, useTwoYear: false, year1Amount: '', year2Amount: '' },
      { type: 'bonus', amount: 0, frequency: 'annual', hoursPerWeek: 40, useTwoYear: true, year1Amount: 18000, year2Amount: 12000 }
    ];
    debtItems = [
      { name: 'Proposed Mortgage', amount: 2600 },
      { name: 'Auto Loan', amount: 450 }
    ];
  } else if (name === 'nurse') {
    document.getElementById('occupation').value = 'Registered Nurse';
    document.getElementById('location').value = 'Chicago, IL';
    incomeItems = [
      { type: 'base', amount: 42, frequency: 'hourly', hoursPerWeek: 36, useTwoYear: false, year1Amount: '', year2Amount: '' },
      { type: 'overtime', amount: 0, frequency: 'annual', hoursPerWeek: 40, useTwoYear: true, year1Amount: 6500, year2Amount: 8200 }
    ];
    debtItems = [
      { name: 'Rent / Mortgage', amount: 1800 },
      { name: 'Student Loan', amount: 320 }
    ];
  } else if (name === 'highDti') {
    document.getElementById('occupation').value = 'Customer Service Representative';
    document.getElementById('location').value = 'Phoenix, AZ';
    incomeItems = [
      { type: 'base', amount: 180000, frequency: 'annual', hoursPerWeek: 40, useTwoYear: false, year1Amount: '', year2Amount: '' }
    ];
    debtItems = [
      { name: 'Proposed Mortgage', amount: 5500 },
      { name: 'Auto + Credit Cards', amount: 1600 }
    ];
  }
  renderInputs();
  recalculate();
}

function addIncomeItem() {
  incomeItems.push({ type: 'base', amount: 0, frequency: 'monthly', hoursPerWeek: 40, useTwoYear: false, year1Amount: '', year2Amount: '' });
  renderInputs();
  recalculate();
}

function removeIncomeItem(idx) {
  incomeItems.splice(idx, 1);
  renderInputs();
  recalculate();
}

function addDebtItem() {
  debtItems.push({ name: 'Monthly Debt', amount: 0 });
  renderInputs();
  recalculate();
}

function removeDebtItem(idx) {
  debtItems.splice(idx, 1);
  renderInputs();
  recalculate();
}

function updateIncomeField(idx, field, value) {
  incomeItems[idx][field] = value;
  if (field === 'type' || field === 'frequency' || field === 'useTwoYear') {
    renderInputs();
  }
  recalculate();
}

function updateDebtField(idx, field, value) {
  debtItems[idx][field] = value;
  recalculate();
}

function renderInputs() {
  const incomeList = document.getElementById('incomeList');
  incomeList.innerHTML = '';

  incomeItems.forEach((item, idx) => {
    const isVariable = VARIABLE_TYPES.includes(item.type);
    const isHourly = item.frequency === 'hourly' && !item.useTwoYear;

    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div class="item-header">
        <span>Income #${idx + 1}</span>
        <button class="danger" onclick="removeIncomeItem(${idx})">Remove</button>
      </div>
      <div class="row">
        <div>
          <label>Type</label>
          <select onchange="updateIncomeField(${idx}, 'type', this.value)">
            ${VALID_TYPES.map(t => `<option value="${t}" ${item.type === t ? 'selected' : ''}>${t}</option>`).join('')}
          </select>
        </div>
        ${isVariable ? `
        <div>
          <label>2-Yr History?</label>
          <select onchange="updateIncomeField(${idx}, 'useTwoYear', this.value === 'true')">
            <option value="false" ${!item.useTwoYear ? 'selected' : ''}>No (Single)</option>
            <option value="true" ${item.useTwoYear ? 'selected' : ''}>Yes (24-mo avg)</option>
          </select>
        </div>` : ''}
      </div>
      ${item.useTwoYear && isVariable ? `
        <div class="row">
          <div>
            <label>Year 1 (Prior Yr $)</label>
            <input type="number" step="0.01" value="${item.year1Amount}" oninput="updateIncomeField(${idx}, 'year1Amount', this.value)" />
          </div>
          <div>
            <label>Year 2 (Recent Yr $)</label>
            <input type="number" step="0.01" value="${item.year2Amount}" oninput="updateIncomeField(${idx}, 'year2Amount', this.value)" />
          </div>
        </div>
      ` : `
        <div class="row">
          <div>
            <label>Amount ($)</label>
            <input type="number" step="0.01" value="${item.amount}" oninput="updateIncomeField(${idx}, 'amount', this.value)" />
          </div>
          <div>
            <label>Frequency</label>
            <select onchange="updateIncomeField(${idx}, 'frequency', this.value)">
              ${VALID_FREQUENCIES.map(f => `<option value="${f}" ${item.frequency === f ? 'selected' : ''}>${f}</option>`).join('')}
            </select>
          </div>
          ${isHourly ? `
          <div>
            <label>Hours / Week</label>
            <input type="number" step="0.5" value="${item.hoursPerWeek}" oninput="updateIncomeField(${idx}, 'hoursPerWeek', this.value)" />
          </div>` : ''}
        </div>
      `}
    `;
    incomeList.appendChild(div);
  });

  const debtList = document.getElementById('debtList');
  debtList.innerHTML = '';
  debtItems.forEach((d, idx) => {
    const div = document.createElement('div');
    div.className = 'item-box';
    div.innerHTML = `
      <div class="row" style="margin-bottom:0;">
        <div>
          <label>Debt Name</label>
          <input type="text" value="${d.name}" oninput="updateDebtField(${idx}, 'name', this.value)" />
        </div>
        <div>
          <label>Monthly Payment ($)</label>
          <input type="number" step="0.01" value="${d.amount}" oninput="updateDebtField(${idx}, 'amount', this.value)" />
        </div>
        <div>
          <button class="danger" onclick="removeDebtItem(${idx})">Remove</button>
        </div>
      </div>
    `;
    debtList.appendChild(div);
  });
}

function formatMoney(n) {
  return '$' + Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function recalculate() {
  const preparedItems = incomeItems.map(item => {
    if (VARIABLE_TYPES.includes(item.type) && item.useTwoYear) {
      return { type: item.type, year1Amount: item.year1Amount, year2Amount: item.year2Amount };
    }
    return { type: item.type, amount: item.amount, frequency: item.frequency, hoursPerWeek: item.hoursPerWeek };
  });

  const incomeRes = calculateQualifyingIncome(preparedItems);
  const dtiRes = calculateDTI(debtItems, incomeRes.totalMonthlyIncome);

  // Annual base pay for benchmark check
  let annualBasePay = 0;
  incomeRes.breakdown.forEach(b => {
    if (b.valid && b.type === 'base') {
      annualBasePay += b.monthlyAmount * 12;
    }
  });

  const occ = document.getElementById('occupation').value;
  const loc = document.getElementById('location').value;
  const benchRes = checkBenchmarks(annualBasePay, occ, loc, BLS_OCCUPATIONS, ACS_LOCATIONS);

  // Update KPIs
  document.getElementById('kpiMonthly').textContent = formatMoney(incomeRes.totalMonthlyIncome);
  document.getElementById('kpiAnnual').textContent = formatMoney(incomeRes.totalMonthlyIncome * 12);
  document.getElementById('kpiDebt').textContent = formatMoney(dtiRes.totalMonthlyDebt);
  document.getElementById('kpiDti').textContent = dtiRes.dtiPercent !== null ? `${dtiRes.dtiPercent.toFixed(1)}%` : 'N/A';

  // Alerts
  const alertsEl = document.getElementById('alertsContainer');
  alertsEl.innerHTML = '';
  const addAlert = (msg, level) => {
    const div = document.createElement('div');
    div.className = `alert ${level}`;
    div.textContent = msg;
    alertsEl.appendChild(div);
  };

  incomeRes.errors.forEach(err => addAlert(`Input Error: ${err}`, 'danger'));
  if (!dtiRes.valid && dtiRes.error) addAlert(`Debt Error: ${dtiRes.error}`, 'danger');
  if (dtiRes.warning) addAlert(dtiRes.warning, 'danger');
  incomeRes.breakdown.forEach(b => {
    if (b.warning) addAlert(`Item #${b.index}: ${b.warning}`, 'warn');
  });
  benchRes.flags.forEach(f => addAlert(`Benchmark Flag: ${f}`, 'warn'));

  if (alertsEl.children.length === 0) {
    addAlert('All income, DTI, and benchmark checks passed with no flags.', 'ok');
  }

  // Breakdown Table
  const tbody = document.getElementById('breakdownBody');
  tbody.innerHTML = '';
  incomeRes.breakdown.forEach(b => {
    const tr = document.createElement('tr');
    const inputDesc = b.valid
      ? (b.formula.includes('yr1') || b.formula.includes('most recent yr') ? '2-yr history' : `${b.frequency}${b.frequency === 'hourly' ? ` (${b.hoursPerWeek}h/wk)` : ''}`)
      : 'Invalid';
    tr.innerHTML = `
      <td>${b.index}</td>
      <td>${b.type}</td>
      <td>${inputDesc}</td>
      <td class="formula">${b.valid ? b.formula : b.error}</td>
      <td><strong>${b.valid ? formatMoney(b.monthlyAmount) : '—'}</strong></td>
    `;
    tbody.appendChild(tr);
  });

  // Benchmark Summary
  const benchEl = document.getElementById('benchmarkSummary');
  const occData = benchRes.occ;
  const locData = benchRes.loc;
  benchEl.innerHTML = `
    <strong>Benchmark Reference:</strong>
    Annual Base Pay: <strong>${formatMoney(annualBasePay)}</strong> |
    BLS OEWS (${occ}): p10 ${formatMoney(occData.p10)}, Median ${formatMoney(occData.p50)}, p90 ${formatMoney(occData.p90)} |
    US Census ACS (${loc}): Median Household Income ${formatMoney(locData.medianHouseholdIncome)}
  `;
}

init();
