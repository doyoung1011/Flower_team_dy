/**
 * 맞춤 추천(CBF/CF) 화면 스크립트.
 * 추천 방식 선택, 재추천, 여행지 카드, 북마크 기능을 서로 분리해 처리한다.
 * 북마크는 여행지 목록 페이지와 동일한 /travel/api/bookmark/* API를 사용한다.
 */
window.addEventListener('DOMContentLoaded', () => {
    const regionSelect = document.getElementById('personal-region');
    const interestsInput = document.getElementById('personal-interests');
    const cbfButton = document.querySelector('[data-action="cbf"]');
    const cfButton = document.querySelector('[data-action="cf"]');
    const retryButton = document.querySelector('[data-action="personalized-retry"]');
    const travelGrid = document.querySelector('.travel-grid');
    const status = document.getElementById('personalized-status');
    const cardTemplate = travelGrid?.querySelector('.travel-card')?.cloneNode(true) || null;

    let selectedMethod = 'cbf';
    let bookmarkCodes = new Set();
    let requestInFlight = false;
    let hasRenderedResults = false;

    // CBF/CF 두 버튼 중 현재 선택한 추천 방식만 시각적으로 활성화한다.
    // 재추천 버튼은 추천 방식 선택 상태에 포함하지 않는다.
    function setActiveMethod(method) {
        selectedMethod = method;
        const isCbf = method === 'cbf';
        cbfButton?.classList.toggle('button--primary', isCbf);
        cfButton?.classList.toggle('button--primary', !isCbf);
        cbfButton?.setAttribute('aria-pressed', String(isCbf));
        cfButton?.setAttribute('aria-pressed', String(!isCbf));
    }

    function showStatus(message, isError = false) {
        if (!status) return;
        status.textContent = message;
        status.dataset.state = isError ? 'error' : 'normal';
    }

    function setRequestLoading(loading) {
        requestInFlight = loading;
        [cbfButton, cfButton, retryButton].forEach((button) => {
            if (button) button.disabled = loading;
        });
        if (travelGrid) travelGrid.setAttribute('aria-busy', String(loading));
    }

    cbfButton?.addEventListener('click', () => {
        if (requestInFlight) return;
        setActiveMethod('cbf');
        requestRecommendation('cbf');
    });

    cfButton?.addEventListener('click', () => {
        if (requestInFlight) return;
        setActiveMethod('cf');
        requestRecommendation('cf');
    });

    // 다시 추천받기는 선택된 추천 방식은 그대로 두고 현재 입력 조건으로 재요청한다.
    retryButton?.addEventListener('click', () => {
        if (requestInFlight) return;
        requestRecommendation(selectedMethod);
    });

    // 여행지 목록 페이지와 동일한 북마크 아이콘 이벤트 위임 처리.
    document.addEventListener('click', async (event) => {
        const button = event.target.closest?.('[data-action="travel-bookmark"]');
        if (!button) return;

        const placeCode = Number(button.dataset.placeCode);
        if (!Number.isInteger(placeCode) || placeCode < 1) {
            showStatus('여행지 코드가 없어 북마크할 수 없습니다.', true);
            return;
        }

        const isBookmarked = button.getAttribute('aria-pressed') === 'true';
        const url = isBookmarked
            ? `/travel/api/bookmark/delete?place_code=${encodeURIComponent(placeCode)}`
            : `/travel/api/bookmark/add?place_code=${encodeURIComponent(placeCode)}`;
        const method = isBookmarked ? 'DELETE' : 'POST';

        button.disabled = true;
        try {
            const response = await fetch(url, { method });
            const result = await response.json();
            if (!response.ok) {
                throw new Error(result.detail || '로그인 후 북마크를 이용할 수 있습니다.');
            }
            if (result.result !== 'success') {
                throw new Error(result.msg || '북마크 처리에 실패했습니다.');
            }

            const nextBookmarked = !isBookmarked;
            if (nextBookmarked) bookmarkCodes.add(placeCode);
            else bookmarkCodes.delete(placeCode);
            button.setAttribute('aria-pressed', String(nextBookmarked));
            const title = button.dataset.placeTitle || '여행지';
            button.setAttribute('aria-label', `${title} ${nextBookmarked ? '북마크 해제' : '북마크'}`);
            showStatus(`${title} ${nextBookmarked ? '북마크에 추가했습니다.' : '북마크를 해제했습니다.'}`);
        } catch (error) {
            showStatus(error.message || '북마크 처리 중 오류가 발생했습니다.', true);
        } finally {
            button.disabled = false;
        }
    });

    async function loadBookmarks() {
        try {
            const response = await fetch('/travel/api/bookmark/codes', { method: 'GET' });
            if (!response.ok) {
                // 비로그인 사용자도 추천 결과는 볼 수 있다. 북마크 클릭 시 로그인 안내를 표시한다.
                if (response.status !== 401) {
                    const result = await response.json().catch(() => ({}));
                    throw new Error(result.detail || '북마크 상태를 불러오지 못했습니다.');
                }
                bookmarkCodes = new Set();
                return;
            }
            const result = await response.json();
            bookmarkCodes = new Set((result.bookmark_codes || []).map(Number));
        } catch (error) {
            bookmarkCodes = new Set();
            showStatus(error.message || '북마크 상태를 불러오지 못했습니다.', true);
        }
    }

    async function requestRecommendation(method) {
        const interests = interestsInput?.value.trim() || '';
        const regionValue = regionSelect?.value || '전체';
        const region = regionValue === '전체' ? null : regionValue;

        if (method === 'cbf' && !interests) {
            showStatus('내 취향 기반 추천을 위해 관심사나 여행 취향을 입력해 주세요.', true);
            return;
        }

        setRequestLoading(true);
        showStatus(method === 'cbf'
            ? '내 취향과 가까운 여행지를 검색하고 있습니다.'
            : '비슷한 사용자들의 북마크와 여행 활동을 분석하고 있습니다.');

        try {
            const historyCodes = Array.isArray(window.FLOWER_USER_HISTORY_PLACE_CODES)
                ? window.FLOWER_USER_HISTORY_PLACE_CODES
                : [];
            const response = await fetch(`/planner/personalized/${method}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ interests, region, history_place_codes: historyCodes })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || '맞춤 추천을 불러오지 못했습니다.');

            await loadBookmarks();
            renderPlaces(Array.isArray(data.places) ? data.places : []);
            hasRenderedResults = true;
            showStatus(buildStatusMessage(data));
        } catch (error) {
            if (!hasRenderedResults && travelGrid) {
                const failed = document.createElement('p');
                failed.className = 'message';
                failed.textContent = '추천 결과를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.';
                travelGrid.replaceChildren(failed);
            }
            showStatus(error.message || '맞춤 추천 중 오류가 발생했습니다.', true);
        } finally {
            setRequestLoading(false);
        }
    }

    // 서버 응답의 place_code를 카드·상세보기·플래너 링크·북마크에 동일하게 연결한다.
    function renderPlaces(places) {
        if (!travelGrid) return;
        if (!cardTemplate) {
            showStatus('여행지 카드 템플릿을 찾을 수 없습니다.', true);
            return;
        }

        const cards = [];
        places.forEach((place) => {
            const placeCode = Number(place.place_code);
            if (!Number.isInteger(placeCode) || placeCode < 1) return;

            const card = cardTemplate.cloneNode(true);
            card.dataset.placeCode = String(placeCode);

            const image = card.querySelector('.card-media img');
            if (image) {
                if (place.place_image) {
                    image.src = place.place_image;
                    image.alt = `${place.place_title || '여행지'} 사진`;
                    image.hidden = false;
                } else {
                    const empty = document.createElement('div');
                    empty.className = 'image-empty';
                    empty.textContent = '등록된 이미지가 없습니다.';
                    image.replaceWith(empty);
                }
            }

            const photoNote = card.querySelector('.photo-note');
            if (photoNote) photoNote.textContent = '맞춤 추천';

            const bookmark = card.querySelector('[data-action="travel-bookmark"]');
            if (bookmark) {
                const bookmarked = bookmarkCodes.has(placeCode);
                bookmark.dataset.placeCode = String(placeCode);
                bookmark.dataset.placeTitle = place.place_title || '여행지';
                bookmark.setAttribute('aria-label', `${place.place_title || '여행지'} ${bookmarked ? '북마크 해제' : '북마크'}`);
                bookmark.setAttribute('aria-pressed', String(bookmarked));
                bookmark.disabled = false;
                // 기존 SVG 아이콘은 그대로 보존한다. 버튼의 textContent는 변경하지 않는다.
            }

            const region = card.querySelector('.card-region');
            if (region) region.textContent = place.place_region || '지역 정보 없음';

            const title = card.querySelector('.title-button');
            if (title) {
                title.textContent = place.place_title || '이름 미상';
                title.href = `/travel/detail?place_code=${encodeURIComponent(placeCode)}`;
            }

            const description = card.querySelector('.card-description');
            if (description) description.textContent = place.place_content || place.place_address || '등록된 여행지 소개가 없습니다.';

            const actions = card.querySelectorAll('.card-actions a');
            if (actions[0]) actions[0].href = `/travel/detail?place_code=${encodeURIComponent(placeCode)}`;
            if (actions[1]) actions[1].href = `/planner?place_code=${encodeURIComponent(placeCode)}`;
            if (actions[2]) actions[2].href = `/board/reviews?reviews_place_code=${encodeURIComponent(placeCode)}`;
            if (actions[3]) actions[3].href = `/board/plans?place_code=${encodeURIComponent(placeCode)}`;
            // 마지막 '내 계획 수정으로' 링크는 기존 마이페이지 경로를 그대로 유지한다.

            cards.push(card);
        });

        if (!cards.length) {
            const empty = document.createElement('p');
            empty.className = 'message';
            empty.textContent = '추천 결과가 없습니다. 관심사나 지역을 바꾸어 다시 시도해 주세요.';
            travelGrid.replaceChildren(empty);
            return;
        }

        travelGrid.replaceChildren(...cards);
    }

    function buildStatusMessage(data) {
        const count = data.count ?? data.places?.length ?? 0;
        if (data.status === 'fallback_to_cbf') {
            return `${data.message || '비슷한 사용자 활동이 부족해 내 취향 기반 추천으로 전환했습니다.'} ${count}개 여행지를 표시합니다.`;
        }
        if (data.status === 'no_results') return '조건에 맞는 여행지를 찾지 못했습니다. 관심사나 지역을 바꾸어 보세요.';
        return `${data.method || '맞춤'} 추천 결과 ${count}개를 표시합니다.`;
    }

    // 예시 카드가 실제 추천 결과로 오해되지 않도록 비우고 CBF 결과를 최초 조회한다.
    setActiveMethod('cbf');
    if (travelGrid) {
        const loadingMessage = document.createElement('p');
        loadingMessage.className = 'message';
        loadingMessage.textContent = '내 취향 기반 추천 여행지를 불러오고 있습니다.';
        travelGrid.replaceChildren(loadingMessage);
    }
    loadBookmarks().finally(() => requestRecommendation('cbf'));
});
