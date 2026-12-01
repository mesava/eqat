'use strict';

(() => {
  function profileFeatures(profile) {
    const features = { ...profile.features };
    for (const [feature, field] of [['photons', 'photon_energies'], ['electrons', 'electron_energies_MeV']]) {
      const energies = profile[field];
      if (!Object.hasOwn(features, feature) && Array.isArray(energies)) {
        features[feature] = energies.length ? 'present' : 'absent';
      }
    }
    const imaging = ['xvi', 'iviewgt'].map((key) => features[key]);
    if (imaging.includes('present')) {
      if (features.imaging_any === 'absent') throw new Error('Проверьте оснащение системы визуализации.');
      features.imaging_any = 'present';
    } else if (imaging.every((state) => state === 'absent') && features.imaging_any !== 'present') {
      features.imaging_any = 'absent';
    }
    return features;
  }

  function itemForProfile(entry, profile, features, labels) {
    if ((profile.scope || 'linac') !== entry.scope) {
      const scopeName = entry.scope === 'ct' ? 'КТ' : 'ускорителя';
      return { ...entry.item, requirements: [], applicability_status: 'not_applicable',
        reason: `Тест относится к профилю ${scopeName}` };
    }
    const requirements = entry.groups.map((group) => {
      const states = group.map((key) => features[key] ?? 'unknown');
      const outcome = states.includes('present') ? 'present' : states.includes('unknown') ? 'unknown' : 'absent';
      return { any_of: Object.fromEntries(group.map((key, index) => [key, states[index]])), outcome };
    });
    for (const [outcome, status, label] of [
      ['absent', 'not_applicable', 'Отсутствует'],
      ['unknown', 'pending_feature_confirmation', 'Уточнить'],
    ]) {
      const names = requirements.filter((check) => check.outcome === outcome)
        .map((check) => Object.keys(check.any_of).map((key) => labels[key] ?? key).join(' или '));
      if (names.length) {
        return { ...entry.item, requirements, applicability_status: status, reason: `${label}: ${names.join(', ')}` };
      }
    }
    return { ...entry.item, requirements, applicability_status: 'eligible_draft',
      reason: 'Профиль удовлетворяет условиям применимости' };
  }

  function report(machine) {
    const lines = ['# Предварительная программа контроля качества', '',
      'Периодичность приведена из каталога. Программа предназначена для проектирования и проверки состава ГК.', '',
      `## ${machine.display_name}`, ''];
    for (const [title, key] of [['Фотоны', 'photon_energies'], ['Электроны, МэВ', 'electron_energies_MeV']]) {
      if (machine[key]?.length) lines.push(`- ${title} — ${machine[key].join(', ')}`);
    }
    lines.push('');
    for (const [status, title] of [
      ['eligible_draft', 'Включено по профилю'],
      ['pending_feature_confirmation', 'Требуется уточнить оснащение или режим'],
      ['not_applicable', 'Вне профиля'],
    ]) {
      const items = machine.items.filter((item) => item.applicability_status === status);
      lines.push(`### ${title} (${items.length})`, '');
      for (const item of items) {
        const detail = status === 'eligible_draft' ? item.frequency_text_unverified : item.reason;
        lines.push(`- **${item.test_code}** — ${item.name}. ${detail}`);
      }
      lines.push('');
    }
    return lines.join('\n');
  }

  function resultForProfile(data, profile) {
    const features = profileFeatures(profile);
    const items = data.catalog.map((entry) => itemForProfile(entry, profile, features, data.labels));
    const summary = {};
    for (const { applicability_status: status } of items) summary[status] = (summary[status] || 0) + 1;
    const machine = {
      machine_id: profile.id, display_name: profile.display_name ?? profile.id,
      scope: profile.scope || 'linac', evaluated_features: features, summary, items,
      photon_energies: profile.photon_energies ?? null,
      electron_energies_MeV: profile.electron_energies_MeV ?? null,
    };
    return { program: { ...data.program, machine_programs: [machine] }, markdown: report(machine) };
  }

  globalThis.eqatPages = { resultForProfile };
})();
