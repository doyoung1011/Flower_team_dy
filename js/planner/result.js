/**
 * LangGraph 응답으로 추천안 3개를 표시하고, 선택한 추천안의 상세·저장을 처리한다.
 * 선택 카드와 상세 일정은 항상 같은 option 객체를 사용한다.
 */
window.addEventListener('DOMContentLoaded', () => {
    const byId = (id) => document.getElementById(id);
    const status = byId('planner-result-status');
    const optionList = byId('planner-option-list');
    const detail = byId('planner-option-detail');
    const titleHeading = byId('selected-plan-title');
    const titleInput = byId('plan-title');
    const theme = byId('selected-plan-theme');
    const daysContainer = byId('selected-plan-days');
    const info = byId('planner-system-info');
    const map = byId('planner-result-map');
    const mapCaption = byId('planner-result-map-caption');
    const selectedPlaceLink = byId('selected-place-detail-link');
    const alternativesSection = byId('weather-alternatives-section');
    const alternativesList = byId('weather-alternative-list');
    const alternativesNotice = byId('weather-alternative-notice');
    const saveSection = byId('planner-save-section');
    const saveStatus = byId('planner-save-status');
    const regenerateButton = byId('planner-regenerate-button');
    const saveNewButton = document.querySelector('[data-action="save-new-plan"]');
    const saveShareButton = document.querySelector('[data-action="save-and-share"]');

    let responseData;
    try {
        const saved = sessionStorage.getItem('flowerPlannerResult');
        if (!saved) throw new Error('결과 데이터가 없습니다.');
        responseData = JSON.parse(saved);
    } catch (error) {
        if (status) status.textContent = '일정 결과를 찾을 수 없습니다. 여행 조건 분석을 먼저 진행해 주세요.';
        if (optionList) {
            const link = document.createElement('a');
            link.href = '/planner';
            link.className = 'button button--primary';
            link.textContent = '여행 조건 분석으로 이동';
            optionList.replaceChildren(link);
        }
        return;
    }

    // planner_node가 일정을 생성하고 directions_node가 경로 정보를 덧붙인다.
    const options = (responseData.directions_node?.plan_options
        || responseData.planner_node?.plan_options || []).slice(0, 3);
    const review = responseData.reviewer_node?.review_result || {};
    const candidates = responseData.search_handoff_node?.place_candidates || [];
    const weatherNode = responseData.weather_handoff_node || {};
    const weather = weatherNode.weather_result || {};
    const weatherAlternatives = weatherNode.weather_alternatives || [];
    const directions = responseData.directions_node?.directions_result || {};
    const regionRecommendations = responseData.region_recommendation_node?.region_recommendations || [];
    const analysis = responseData.query_node?.result?.분석결과 || {};
    const question = responseData.question || responseData.query_node?.question || {};
    let selectedOption = options[0] || null;
    let saving = false;
    let kakaoMap = null;
    let mapMarkers = [];
    let mapPolylines = [];
    let mapInfoWindow = null;
    let mapLoadStarted = false;

    if (!options.length) {
        if (status) status.textContent = '일정 초안을 만들지 못했습니다. 검색 결과와 여행 조건을 확인한 뒤 다시 시도해 주세요.';
        return;
    }

    if (status) {
        status.textContent = review.message || `추천 일정 ${options.length}개가 준비되었습니다. 마음에 드는 일정의 상세보기를 눌러 확인해 주세요.`;
    }

    function createElement(tag, className, text) {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (text !== undefined && text !== null) element.textContent = String(text);
        return element;
    }

    function getAllStops(option) {
        return (option?.days || []).flatMap((day) => (day.places || []).map((place) => ({ day, place })));
    }

    function renderOptionCards() {
        optionList.replaceChildren();
        options.forEach((option, index) => {
            const isSelected = option === selectedOption;
            const card = createElement('article', `option-card${isSelected ? ' is-selected' : ''}`);
            const badge = createElement('span', 'status', isSelected ? '선택된 추천안' : `추천안 ${index + 1}`);
            const heading = createElement('h2', '', option.title || `추천 일정 ${index + 1}`);
            const stopCount = getAllStops(option).length;
            const dayCount = (option.days || []).length;
            const region = option.destination_region ? `${option.destination_region} · ` : '';
            const description = createElement('p', '', `${region}${option.theme || '여행 테마 미정'} · ${dayCount}일 · 주요 방문지 ${stopCount}곳`);
            const button = createElement('button', `button${isSelected ? ' button--primary' : ''}`, '이 추천안 선택·상세보기');
            button.type = 'button';
            button.addEventListener('click', () => selectOption(index));
            card.append(badge, heading, description, button);
            optionList.appendChild(card);
        });
    }

    function selectOption(index) {
        if (!options[index]) return;
        selectedOption = options[index];
        renderOptionCards();
        renderOption(selectedOption);
        if (titleInput) titleInput.value = selectedOption.title || `AI 여행계획 ${index + 1}`;
        try {
            sessionStorage.setItem('flowerPlannerSelectedOption', JSON.stringify({ option_index: index + 1 }));
        } catch (_) { /* 선택 화면 동작은 유지한다. */ }
    }

    function clearMapOverlays() {
        mapMarkers.forEach((marker) => marker.setMap(null));
        mapPolylines.forEach((line) => line.setMap(null));
        mapMarkers = [];
        mapPolylines = [];
        if (mapInfoWindow) mapInfoWindow.close();
    }

    function getCoordinate(place) {
        const longitude = Number(place?.place_longitude ?? place?.longitude ?? place?.mapx);
        const latitude = Number(place?.place_latitude ?? place?.latitude ?? place?.mapy);
        if (!Number.isFinite(longitude) || !Number.isFinite(latitude)) return null;
        if (longitude < -180 || longitude > 180 || latitude < -90 || latitude > 90) return null;
        if (longitude === 0 && latitude === 0) return null;
        return { longitude, latitude };
    }

    function renderMapPins(option) {
        if (!map) return;
        const stops = getAllStops(option).map(({ day, place }) => ({
            day, place, coordinate: getCoordinate(place),
        }));
        const validStops = stops.filter((item) => item.coordinate);

        if (!window.kakao?.maps?.load) {
            if (mapCaption) {
                mapCaption.dataset.state = 'error';
                mapCaption.textContent = '카카오 지도 SDK를 불러오지 못했습니다. KAKAO_MAP_API_KEY(JavaScript 키)와 Web 플랫폼 도메인 설정을 확인해 주세요.';
            }
            return;
        }

        const drawMap = () => {
            if (!validStops.length) {
                if (mapCaption) {
                    mapCaption.dataset.state = 'error';
                    mapCaption.textContent = '방문지 좌표가 없어 지도에 표시할 수 없습니다.';
                }
                return;
            }

            const first = validStops[0].coordinate;
            const center = new kakao.maps.LatLng(first.latitude, first.longitude);
            if (!kakaoMap) {
                kakaoMap = new kakao.maps.Map(map, {
                    center,
                    level: 8,
                });
                mapInfoWindow = new kakao.maps.InfoWindow({ zIndex: 10 });
            }
            clearMapOverlays();

            const bounds = new kakao.maps.LatLngBounds();
            validStops.forEach(({ day, place, coordinate }, index) => {
                const position = new kakao.maps.LatLng(coordinate.latitude, coordinate.longitude);
                bounds.extend(position);

                const markerNode = document.createElement('div');
                markerNode.className = 'planner-map-number-marker';
                markerNode.textContent = String(index + 1);
                markerNode.setAttribute('aria-label', `${index + 1}번 방문지 ${place.place_title || ''}`);
                const overlay = new kakao.maps.CustomOverlay({
                    position, content: markerNode, yAnchor: 1.15, zIndex: 5,
                });
                overlay.setMap(kakaoMap);
                mapMarkers.push(overlay);

                markerNode.addEventListener('click', () => {
                    const content = document.createElement('div');
                    content.className = 'planner-map-info';
                    const title = document.createElement('strong');
                    title.textContent = place.place_title || `방문지 ${index + 1}`;
                    const meta = document.createElement('p');
                    meta.textContent = `${day.day || ''}일차 · ${index + 1}번째 방문`;
                    content.append(title, meta);
                    mapInfoWindow.setContent(content);
                    mapInfoWindow.setPosition(position);
                    mapInfoWindow.open(kakaoMap);
                });
            });

            // 실제 자동차 길찾기 API가 반환한 도로 좌표만 경로선으로 표시한다.
            // 대중교통 링크나 좌표만 있는 구간을 실제 경로인 것처럼 직선으로 연결하지 않는다.
            (option.days || []).forEach((day) => {
                (day.directions || []).forEach((route) => {
                    const path = (route.path || []).map((point) => {
                        if (!Array.isArray(point) || point.length < 2) return null;
                        const lng = Number(point[0]);
                        const lat = Number(point[1]);
                        if (!Number.isFinite(lng) || !Number.isFinite(lat)) return null;
                        return new kakao.maps.LatLng(lat, lng);
                    }).filter(Boolean);
                    if (route.status === 'completed' && path.length >= 2) {
                        const polyline = new kakao.maps.Polyline({
                            map: kakaoMap, path, strokeWeight: 5,
                            strokeColor: '#16745d', strokeOpacity: 0.85, strokeStyle: 'solid',
                        });
                        mapPolylines.push(polyline);
                        path.forEach((point) => bounds.extend(point));
                    }
                });
            });

            kakaoMap.setBounds(bounds);
            kakao.maps.event.trigger(kakaoMap, 'resize');
            if (mapCaption) {
                mapCaption.dataset.state = 'normal';
                const missing = stops.length - validStops.length;
                const hasRoadPath = mapPolylines.length > 0;
                mapCaption.textContent = `방문지 ${validStops.length}곳 표시${missing ? ` · 좌표 누락 ${missing}곳 제외` : ''}${hasRoadPath ? ' · 자동차 실제 도로 경로 표시' : ' · 실제 도로 경로는 길찾기 응답이 있는 구간만 표시'}`;
            }
        };

        if (!mapLoadStarted) {
            mapLoadStarted = true;
            kakao.maps.load(drawMap);
        } else if (kakaoMap) {
            drawMap();
        } else {
            kakao.maps.load(drawMap);
        }
    }

    function renderOption(option) {
        if (!option) return;
        titleHeading.textContent = option.title || '선택한 일정';
        theme.textContent = [option.destination_region, option.theme].filter(Boolean).join(' · ');
        daysContainer.replaceChildren();

        (option.days || []).forEach((day) => {
            const section = createElement('section', 'day-card');
            const heading = createElement('h3', '', `${day.day || ''}일차`);
            section.appendChild(heading);

            (day.places || []).forEach((place, index) => {
                const stop = createElement('div', 'schedule-stop');
                const order = createElement('span', 'stop-order', index + 1);
                const body = document.createElement('div');
                const placeTitle = createElement('strong', '', place.place_title || '여행지');
                const timeText = place.start_time && place.end_time
                    ? `${place.start_time}~${place.end_time}`
                    : (place.time_slot || '방문 시간 미정');
                const reason = createElement('p', '', `${timeText} · ${place.reason || '세부 일정 확인 필요'}`);
                body.append(placeTitle, reason);
                if (place.budget_estimate !== null && place.budget_estimate !== undefined && place.budget_estimate !== '') {
                    const budget = Number(place.budget_estimate);
                    if (Number.isFinite(budget)) {
                        body.appendChild(createElement('p', 'field-help', `방문지 예상 비용 ${budget.toLocaleString('ko-KR')}원 · AI 참고 추정치`));
                    }
                } else {
                    body.appendChild(createElement('p', 'field-help', '방문지 예산 미산정'));
                }
                if (place.recommendation_source === 'WEATHER_ALTERNATIVE') {
                    body.appendChild(createElement('small', 'field-help', '악천후 대비 실내 대체 후보'));
                }
                stop.append(order, body);
                if (place.place_code !== undefined && place.place_code !== null) {
                    const link = createElement('a', 'text-link', '여행지 보기');
                    link.href = `/travel/detail?place_code=${encodeURIComponent(place.place_code)}`;
                    link.target = '_blank';
                    link.rel = 'noopener noreferrer';
                    stop.appendChild(link);
                }
                section.appendChild(stop);
            });

            const routeList = day.directions || [];
            routeList.forEach((route) => {
                if (route.status === 'external_link' && route.transit_url) {
                    const link = createElement('a', 'text-link', '대중교통 경로 확인');
                    link.href = route.transit_url;
                    link.target = '_blank';
                    link.rel = 'noopener noreferrer';
                    section.appendChild(link);
                }
            });
            const completedRoutes = routeList.filter((route) => route.status === 'completed');
            if (completedRoutes.length) {
                const distance = completedRoutes.reduce((sum, route) => sum + Number(route.distance_m || 0), 0);
                const duration = completedRoutes.reduce((sum, route) => sum + Number(route.duration_sec || 0), 0);
                section.appendChild(createElement('p', 'field-help', `카카오 자동차 길찾기 참고값 · 약 ${(distance / 1000).toFixed(1)}km · 약 ${Math.round(duration / 60)}분`));
            }
            daysContainer.appendChild(section);
        });

        const weatherSummary = (weather.by_region || []).length
            ? weather.by_region.map((item) => `${item.region || '지역 미상'}: ${summarizeWeather(item.weather)}`).join(' / ')
            : (weather.reason || '확인 불가');
        const routeSummary = directions.notice || directions.reason || (
            directions.total_routes ? `${directions.completed_routes || directions.link_count || 0}/${directions.total_routes} 구간 확인` : '조회 구간 없음'
        );
        const infoRows = [
            ['추천 지역', regionRecommendations.map((item) => item.region).filter(Boolean).join(', ') || option.destination_region || '목적지 지정'],
            ['목적지', analysis.목적지 || '미정'],
            ['여행 기간', `${analysis.여행시작일 || '미정'} ~ ${analysis.여행종료일 || '미정'}`],
            ['예산', formatBudget(analysis.예산)],
            ['검색 후보', `${candidates.length}개 (일정에는 하루 최대 3곳 반영)`],
            ['날씨', weatherSummary],
            ['이동·환승', routeSummary],
            ['일정 검토', review.passed ? '후보 장소 사용 검증 통과' : '추가 확인 필요'],
        ];
        info.replaceChildren();
        infoRows.forEach(([label, value]) => {
            info.append(createElement('dt', '', label), createElement('dd', '', value));
        });

        const firstStop = getAllStops(option)[0]?.place;
        if (selectedPlaceLink) {
            selectedPlaceLink.href = firstStop?.place_code !== undefined
                ? `/travel/detail?place_code=${encodeURIComponent(firstStop.place_code)}`
                : '/travel/list';
        }
        detail.hidden = false;
        renderMapPins(option);
        if (saveSection) saveSection.hidden = false;
    }

    function summarizeWeather(item) {
        if (!item || item.status !== 'completed') return item?.reason || '예보 확인 불가';
        const forecast = item.forecast || {};
        if (item.forecast_type === 'mid_term') {
            const morning = forecast.weather_am || '오전 미정';
            const afternoon = forecast.weather_pm || '오후 미정';
            const rain = Math.max(Number(forecast.rain_probability_am || 0), Number(forecast.rain_probability_pm || 0));
            const low = forecast.min_temperature;
            const high = forecast.max_temperature;
            const temp = low !== undefined && high !== undefined ? ` · ${low}~${high}℃` : '';
            return `${morning}/${afternoon} · 강수확률 최대 ${rain}%${temp}`;
        }
        const values = Object.values(forecast).filter((value) => value && typeof value === 'object');
        const maxRain = Math.max(0, ...values.map((value) => Number(value.POP || 0)));
        const precipitation = values.some((value) => !['0', '없음', 'undefined'].includes(String(value.PTY ?? '0'))) ? '강수 예상' : '강수 신호 없음';
        const temperatures = values.map((value) => Number(value.TMP)).filter(Number.isFinite);
        const temp = temperatures.length ? ` · ${Math.min(...temperatures)}~${Math.max(...temperatures)}℃` : '';
        return `${precipitation} · 강수확률 최대 ${maxRain}%${temp}`;
    }

    function formatBudget(budget) {
        if (!budget || budget.금액 === undefined || budget.금액 === '미정') return '미정';
        const amount = Number.isFinite(Number(budget.금액)) ? Number(budget.금액).toLocaleString('ko-KR') : String(budget.금액);
        return `${amount} ${budget.단위 || ''} · ${budget.기준 || '기준 미정'}`.trim();
    }

    function renderWeatherAlternatives() {
        if (!weatherAlternatives.length || !alternativesSection || !alternativesList) return;
        alternativesSection.hidden = false;
        alternativesList.replaceChildren();
        const visible = weatherAlternatives.slice(0, 3);
        if (alternativesNotice) {
            alternativesNotice.textContent = weatherAlternatives.length > 3
                ? `대체 후보 ${weatherAlternatives.length}개 중 최대 3개만 표시합니다. 실제 방문지는 선택한 일정의 하루 3곳 이내에서 조정해 주세요.`
                : '악천후 가능성이 확인된 지역에서 검색한 대체 후보입니다. 실제 운영 여부는 방문 전에 확인해 주세요.';
        }
        visible.forEach((place) => {
            const card = createElement('article', 'option-card');
            card.append(
                createElement('h3', '', place.place_title || '실내 대체 여행지'),
                createElement('p', '', [place.place_region, place.place_address].filter(Boolean).join(' · '))
            );
            if (place.place_code !== undefined && place.place_code !== null) {
                const link = createElement('a', 'text-link', '여행지 보기');
                link.href = `/travel/detail?place_code=${encodeURIComponent(place.place_code)}`;
                link.target = '_blank';
                link.rel = 'noopener noreferrer';
                card.appendChild(link);
            }
            alternativesList.appendChild(card);
        });
    }

    async function saveSelectedPlan(shareAfterSave) {
        if (!selectedOption || saving) return;
        const planTitle = (titleInput?.value || selectedOption.title || 'AI 여행계획').trim();
        if (!planTitle) {
            alert('저장할 여행계획 제목을 입력해 주세요.');
            titleInput?.focus();
            return;
        }
        if (planTitle.length > 200) {
            alert('여행계획 제목은 200자 이내로 입력해 주세요.');
            titleInput?.focus();
            return;
        }

        saving = true;
        [saveNewButton, saveShareButton].forEach((button) => { if (button) button.disabled = true; });
        if (saveStatus) saveStatus.textContent = '선택한 일정을 저장하고 있습니다.';
        try {
            const response = await fetch('/planner/save', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    option: selectedOption,
                    plan_title: planTitle,
                    analysis,
                    question,
                    weather_result: weather,
                    share_after_save: Boolean(shareAfterSave),
                }),
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.detail || data.message || '여행계획 저장에 실패했습니다.');
            if (saveStatus) saveStatus.textContent = data.message || '여행계획을 저장했습니다.';
            if (shareAfterSave) {
                window.location.href = data.redirect_url || `/board/plans/write?plan_code=${encodeURIComponent(data.plan_code)}`;
            } else {
                alert(`${data.message || '여행계획을 저장했습니다.'}\n내 여행계획에서 확인할 수 있습니다.`);
                window.location.href = data.redirect_url || '/mypage/plans';
            }
        } catch (error) {
            console.error('여행계획 저장 오류:', error);
            if (saveStatus) saveStatus.textContent = error.message || '여행계획 저장 중 오류가 발생했습니다.';
            alert(error.message || '여행계획 저장 중 오류가 발생했습니다.');
            saving = false;
            [saveNewButton, saveShareButton].forEach((button) => { if (button) button.disabled = false; });
        }
    }

    saveNewButton?.addEventListener('click', () => saveSelectedPlan(false));
    saveShareButton?.addEventListener('click', () => saveSelectedPlan(true));

    regenerateButton?.addEventListener('click', async () => {
        if (regenerateButton.disabled) return;
        const originalText = regenerateButton.textContent;
        regenerateButton.disabled = true;
        regenerateButton.textContent = '다시 추천하는 중...';
        if (status) status.textContent = '현재 조건으로 새로운 일정을 구성하고 있습니다.';
        try {
            const response = await fetch('/planner/langgraph_test', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question,
                    condition_check: 'OK',
                    additional_check: 'OK',
                    result: responseData.query_node?.result || {},
                }),
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.detail || '일정 재추천에 실패했습니다.');
            if (!data.planner_node?.plan_options?.length) throw new Error('새로운 일정 초안을 만들지 못했습니다.');
            sessionStorage.setItem('flowerPlannerResult', JSON.stringify(data));
            sessionStorage.removeItem('flowerPlannerSelectedOption');
            window.location.reload();
        } catch (error) {
            console.error('일정 재추천 실패:', error);
            if (status) status.textContent = error.message || '일정 재추천에 실패했습니다.';
            alert(error.message || '일정 재추천에 실패했습니다.');
            regenerateButton.disabled = false;
            regenerateButton.textContent = originalText;
        }
    });

    renderOptionCards();
    renderOption(selectedOption);
    renderWeatherAlternatives();
    if (titleInput) titleInput.value = selectedOption.title || 'AI 여행계획';
});
