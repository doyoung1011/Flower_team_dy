/** 선택한 추천 일정 하나를 URL별 상세 페이지에 표시한다. */
window.addEventListener('DOMContentLoaded', () => {
  const root = document.getElementById('planner-option-detail-root');
  const number = Number(root?.dataset.optionNo || 0);
  const title = document.getElementById('option-detail-title');
  const theme = document.getElementById('option-detail-theme');
  const status = document.getElementById('option-detail-status');
  const days = document.getElementById('option-detail-days');
  let saved;
  try { saved = JSON.parse(sessionStorage.getItem('flowerPlannerSelectedOption') || 'null'); } catch (_) { saved = null; }
  if (!saved || saved.option_index !== number || !saved.option) {
    status.textContent = '선택한 일정 데이터가 없습니다. 추천 일정 목록에서 다시 선택해 주세요.';
    return;
  }
  const option = saved.option;
  title.textContent = option.title || `추천 일정 ${number}`;
  theme.textContent = [option.destination_region, option.theme].filter(Boolean).join(' · ');
  status.textContent = '검색된 여행지 후보를 기반으로 생성된 일정 초안입니다. 운영시간과 예약 여부는 방문 전에 확인해 주세요.';
  (option.days || []).forEach((day) => {
    const section = document.createElement('section'); section.className = 'day-card';
    const heading = document.createElement('h2'); heading.textContent = `${day.day || ''}일차`; section.appendChild(heading);
    (day.places || []).forEach((place, index) => {
      const stop = document.createElement('div'); stop.className = 'schedule-stop';
      const order = document.createElement('span'); order.className = 'stop-order'; order.textContent = String(index + 1);
      const body = document.createElement('div'); const name = document.createElement('strong'); name.textContent = place.place_title || '여행지';
      const description = document.createElement('p'); description.textContent = [place.place_region, place.time_slot, place.reason].filter(Boolean).join(' · '); body.append(name, description);
      stop.append(order, body);
      if (place.place_code) { const link = document.createElement('a'); link.className = 'text-link'; link.href = `/travel/detail?place_code=${encodeURIComponent(place.place_code)}`; link.textContent = '여행지 보기'; stop.appendChild(link); }
      section.appendChild(stop);
    });
    const routes = (day.directions || []).filter((route) => route.status === 'completed');
    if (routes.length) { const summary = document.createElement('p'); summary.className = 'field-help'; const meters = routes.reduce((sum, route) => sum + Number(route.distance_m || 0), 0); const seconds = routes.reduce((sum, route) => sum + Number(route.duration_sec || 0), 0); summary.textContent = `카카오 자동차 길찾기 참고값 · 약 ${(meters / 1000).toFixed(1)}km · 약 ${Math.round(seconds / 60)}분`; section.appendChild(summary); }
    days.appendChild(section);
  });
});
