/**
 * Loan Income Qualification Engine (Tier 1 + Tier 2)
 * Pure functions with no DOM dependencies for easy testing.
 */

const VALID_TYPES = ['base', 'overtime', 'bonus', 'commission', 'rental', 'other'];
const VALID_FREQUENCIES = ['hourly', 'weekly', 'bi-weekly', 'semi-monthly', 'monthly', 'annual'];
const VARIABLE_TYPES = ['overtime', 'bonus', 'commission'];

/**
 * Normalizes a single Tier 1 income item to a monthly amount.
 * @param {Object} item
 * @param {string} item.type - base | overtime | bonus | commission | rental | other
 * @param {number} item.amount - dollar amount for the given frequency
 * @param {string} item.frequency - hourly | weekly | bi-weekly | semi-monthly | monthly | annual
 * @param {number} [item.hoursPerWeek] - required if frequency === 'hourly'
 * @returns {{ valid: boolean, monthlyAmount: number, formula: string, error?: string }}
 */
function calculateMonthlyIncomeItem(item) {
  if (!item || typeof item !== 'object') {
    return { valid: false, monthlyAmount: 0, formula: '', error: 'Invalid income item.' };
  }

  const type = String(item.type || '').toLowerCase().trim();
  const frequency = String(item.frequency || '').toLowerCase().trim();
  const amount = Number(item.amount);

  if (!VALID_TYPES.includes(type)) {
    return { valid: false, monthlyAmount: 0, formula: '', error: `Unknown income type: "${item.type}".` };
  }

  // Tier 2: 2-year variable income averaging for overtime, bonus, commission
  const hasTwoYearHistory =
    VARIABLE_TYPES.includes(type) &&
    item.year1Amount !== undefined && item.year1Amount !== null && item.year1Amount !== '' &&
    item.year2Amount !== undefined && item.year2Amount !== null && item.year2Amount !== '';

  if (hasTwoYearHistory) {
    const y1 = Number(item.year1Amount);
    const y2 = Number(item.year2Amount);
    if (Number.isNaN(y1) || y1 < 0 || Number.isNaN(y2) || y2 < 0) {
      return { valid: false, monthlyAmount: 0, formula: '', error: '2-year history amounts must be non-negative numbers.' };
    }
    if (y2 < y1) {
      const monthlyAmount = Math.round((y2 / 12) * 100) / 100;
      return {
        valid: true,
        monthlyAmount,
        declining: true,
        warning: `Declining ${type} income (Year 2 $${y2.toFixed(2)} < Year 1 $${y1.toFixed(2)}): using most recent year only.`,
        formula: `$${y2.toFixed(2)} (most recent yr) ÷ 12 mos = $${monthlyAmount.toFixed(2)}/mo`
      };
    }
    const monthlyAmount = Math.round(((y1 + y2) / 24) * 100) / 100;
    return {
      valid: true,
      monthlyAmount,
      declining: false,
      formula: `($${y1.toFixed(2)} yr1 + $${y2.toFixed(2)} yr2) ÷ 24 mos = $${monthlyAmount.toFixed(2)}/mo`
    };
  }

  if (!VALID_FREQUENCIES.includes(frequency)) {
    return { valid: false, monthlyAmount: 0, formula: '', error: `Unknown frequency: "${item.frequency}".` };
  }

  if (Number.isNaN(amount) || amount < 0) {
    return { valid: false, monthlyAmount: 0, formula: '', error: 'Amount must be a non-negative number.' };
  }

  let monthlyAmount = 0;
  let formula = '';

  switch (frequency) {
    case 'hourly': {
      const hours = Number(item.hoursPerWeek);
      if (item.hoursPerWeek === undefined || item.hoursPerWeek === null || item.hoursPerWeek === '' || Number.isNaN(hours) || hours <= 0) {
        return { valid: false, monthlyAmount: 0, formula: '', error: 'Hours per week is required and must be > 0 for hourly pay.' };
      }
      monthlyAmount = (amount * hours * 52) / 12;
      formula = `$${amount.toFixed(2)}/hr × ${hours} hrs/wk × 52 wks ÷ 12 mos = $${monthlyAmount.toFixed(2)}/mo`;
      break;
    }
    case 'weekly':
      monthlyAmount = (amount * 52) / 12;
      formula = `$${amount.toFixed(2)}/wk × 52 wks ÷ 12 mos = $${monthlyAmount.toFixed(2)}/mo`;
      break;
    case 'bi-weekly':
      monthlyAmount = (amount * 26) / 12;
      formula = `$${amount.toFixed(2)}/bi-wk × 26 periods ÷ 12 mos = $${monthlyAmount.toFixed(2)}/mo`;
      break;
    case 'semi-monthly':
      monthlyAmount = amount * 2;
      formula = `$${amount.toFixed(2)}/semi-mo × 2 = $${monthlyAmount.toFixed(2)}/mo`;
      break;
    case 'monthly':
      monthlyAmount = amount;
      formula = `$${amount.toFixed(2)}/mo × 1 = $${monthlyAmount.toFixed(2)}/mo`;
      break;
    case 'annual':
      monthlyAmount = amount / 12;
      formula = `$${amount.toFixed(2)}/yr ÷ 12 mos = $${monthlyAmount.toFixed(2)}/mo`;
      break;
  }

  return {
    valid: true,
    monthlyAmount: Math.round(monthlyAmount * 100) / 100,
    formula
  };
}

/**
 * Calculates total qualifying monthly income for a list of Tier 1 income items.
 * @param {Array<Object>} items
 * @returns {{ valid: boolean, totalMonthlyIncome: number, breakdown: Array<Object>, errors: Array<string> }}
 */
function calculateQualifyingIncome(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return {
      valid: false,
      totalMonthlyIncome: 0,
      breakdown: [],
      errors: ['At least one income item is required.']
    };
  }

  const breakdown = [];
  const errors = [];
  let total = 0;

  items.forEach((item, idx) => {
    const res = calculateMonthlyIncomeItem(item);
    if (!res.valid) {
      errors.push(`Item ${idx + 1}: ${res.error}`);
    } else {
      total += res.monthlyAmount;
    }
    breakdown.push({
      index: idx + 1,
      type: item.type,
      frequency: item.frequency,
      amount: item.amount,
      hoursPerWeek: item.hoursPerWeek,
      ...res
    });
  });

  return {
    valid: errors.length === 0,
    totalMonthlyIncome: Math.round(total * 100) / 100,
    breakdown,
    errors
  };
}

/**
 * Tier 2: Calculates Debt-to-Income (DTI) ratio from monthly debt payments.
 * Flags DTI > 45%.
 * @param {Array<{name?: string, amount: number}>} debts
 * @param {number} qualifyingMonthlyIncome
 */
function calculateDTI(debts, qualifyingMonthlyIncome) {
  if (!Array.isArray(debts) || debts.length === 0) {
    return { valid: true, totalMonthlyDebt: 0, dtiRatio: 0, dtiPercent: 0, flagged: false, warning: null };
  }

  let totalMonthlyDebt = 0;
  for (let i = 0; i < debts.length; i++) {
    const amt = Number(debts[i].amount);
    if (Number.isNaN(amt) || amt < 0) {
      return { valid: false, totalMonthlyDebt: 0, dtiRatio: null, dtiPercent: null, flagged: false, error: `Debt item ${i + 1} must be a non-negative number.` };
    }
    totalMonthlyDebt += amt;
  }

  totalMonthlyDebt = Math.round(totalMonthlyDebt * 100) / 100;
  if (!qualifyingMonthlyIncome || qualifyingMonthlyIncome <= 0) {
    return {
      valid: true,
      totalMonthlyDebt,
      dtiRatio: null,
      dtiPercent: null,
      flagged: true,
      warning: 'Cannot compute DTI: qualifying monthly income is $0.'
    };
  }

  const dtiRatio = totalMonthlyDebt / qualifyingMonthlyIncome;
  const dtiPercent = Math.round(dtiRatio * 10000) / 100;
  const flagged = dtiRatio > 0.45;

  return {
    valid: true,
    totalMonthlyDebt,
    dtiRatio,
    dtiPercent,
    flagged,
    warning: flagged ? `High DTI (${dtiPercent.toFixed(1)}%): exceeds 45.0% underwriting threshold.` : null
  };
}

/**
 * Tier 2: Compares applicant's annual base pay against BLS OEWS occupation percentiles
 * and US Census ACS local median household income.
 * Flags: < 10th percentile, > 90th percentile, or > 2x local median.
 */
function checkBenchmarks(annualBasePay, occupation, location, blsData, acsData) {
  const flags = [];
  const occ = blsData && occupation ? blsData[occupation] : null;
  const loc = acsData && location ? acsData[location] : null;

  if (annualBasePay < 0 || Number.isNaN(Number(annualBasePay))) {
    return { flags: ['Invalid annual base pay for benchmark check.'], occ, loc };
  }

  if (occ) {
    if (annualBasePay < occ.p10) {
      flags.push(`Base pay ($${annualBasePay.toLocaleString()}/yr) is below the 10th percentile ($${occ.p10.toLocaleString()}/yr) for ${occupation}.`);
    } else if (annualBasePay > occ.p90) {
      flags.push(`Base pay ($${annualBasePay.toLocaleString()}/yr) is above the 90th percentile ($${occ.p90.toLocaleString()}/yr) for ${occupation}.`);
    }
  }

  if (loc && annualBasePay > loc.medianHouseholdIncome * 2) {
    flags.push(`Base pay ($${annualBasePay.toLocaleString()}/yr) is more than 2× the local median ($${loc.medianHouseholdIncome.toLocaleString()}/yr) in ${location}.`);
  }

  return { flags, occ, loc };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    VALID_TYPES,
    VALID_FREQUENCIES,
    VARIABLE_TYPES,
    calculateMonthlyIncomeItem,
    calculateQualifyingIncome,
    calculateDTI,
    checkBenchmarks
  };
}
