/**
 * 기존 여행계획의 일부 수정 화면 스크립트.
 * 기존 계획 전체를 다시 생성하지 않고, 선택한 날짜/구간의 대체 후보만 조회한다.
 * 실제 기존 계획은 서버가 window.FLOWER_EDIT_PLAN에 넣어 전달해야 한다.
 */
window.addEventListener('DOMContentLoaded', () => {
    const editDay = document.getElementById('edit-day');
    const editRequest = document.getElementById('edit-request');
    const destination = document.getElementById('destination');
    const analyzeButton = document.querySelector('[data-action="query-agent"]');
    const previewButton = document.querySelector('[data-action="generate-plan"]');
    const retryButton = document.querySelector('[data-action="retry-plan"]');

    let lastCandidates = [];
    let selectedCandidate = null;
    let selectedScheduleCode = null;
    let planData = null;

    const status = createStatusArea();
    const candidateArea = createCandidateArea();
    const applyButton = document.createElement('button');
    applyButton.type = 'button';
    applyButton.className = 'button button--primary';
    applyButton.textContent = '선택한 장소로 일정 수정 저장';
    applyButton.hidden = true;
    candidateArea.appendChild(applyButton);
    applyButton.addEventListener('click', applySelectedCandidate);
    loadPlanFromUrl();

    /** URL의 plan_code로 로그인 회원의 실제 일정을 불러온다. */
    async function loadPlanFromUrl() {
        const planCode = Number(new URLSearchParams(window.location.search).get('plan_code'));
        if (!planCode) return;
        showStatus('저장된 여행 계획을 불러오고 있습니다.');
        try {
            const response = await fetch(`/planner/api/plans/${planCode}`);
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || '여행 계획 조회에 실패했습니다.');
            planData = data;
            const schedules = data.schedules || [];
            const grouped = new Map();
            schedules.forEach((item) => {
                const day = Number(item.schedule_day);
                if (!grouped.has(day)) grouped.set(day, []);
                grouped.get(day).push(item);
            });
            window.FLOWER_EDIT_PLAN = {
                plan: data.plan,
                schedules,
                days: [...grouped.entries()].sort((a, b) => a[0] - b[0]).map(([day, places]) => ({ day, places }))
            };
            showStatus(`'${data.plan.plan_title || '여행 계획'}' 일정을 불러왔습니다. 수정할 날짜와 요청을 입력해 주세요.`);
        } catch (error) {
            showStatus(error.message || '여행 계획을 불러오지 못했습니다.', true);
        }
    }

    // 자연어 조건 분석은 공통 플래너 API를 이용한다.
    analyzeButton?.addEventListener('click', async () => {
        const question = collectVisibleInputs();
        if (!question.origin || !question.start_date || !question.end_date || !question.people) {
            showStatus('출발지, 여행 시작일, 여행 종료일, 여행 인원을 확인해 주세요.', true);
            return;
        }
        await sendAnalysis(question, analyzeButton);
    });

    // 일정 생성 버튼은 기존 계획이 전달된 경우에만 부분 수정 후보 검색으로 사용한다.
    previewButton?.addEventListener('click', () => requestEditPreview(previewButton));
    retryButton?.addEventListener('click', () => requestEditPreview(retryButton));

    /** 현재 화면에 입력된 조건을 모은다. 숨겨진 입력과 추가 답변은 제외한다. */
    function collectVisibleInputs() {
        const values = {};
        document.querySelectorAll('input[name], select[name], textarea[name]').forEach((field) => {
            if (field.disabled || field.readOnly || field.closest('[hidden]')) return;
            if (field.type === 'checkbox') values[field.name] = field.checked;
            else if (field.type !== 'radio' || field.checked) values[field.name] = field.value.trim();
        });
        return values;
    }

    /** 분석 결과를 서버에서 받고 화면의 분석된 조건을 갱신한다. */
    async function sendAnalysis(question, button) {
        setLoading(button, true);
        showStatus('여행 조건을 분석하고 있습니다.');
        try {
            const response = await fetch('/planner/langgraph_test', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question, condition_check: 'NO', additional_check: 'NO', result: {}, additional_query: { 질문: [] } })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || '조건 분석에 실패했습니다.');
            renderAnalysis(data.result?.분석결과 || {});
            const questions = data.additional_query?.질문 || data.result?.확인필요 || [];
            showStatus(questions.length ? `추가 확인이 필요합니다: ${questions.join(' / ')}` : '조건 분석이 완료되었습니다. 기존 일정의 수정 구간을 입력해 주세요.');
        } catch (error) {
            showStatus(error.message || '조건 분석 중 오류가 발생했습니다.', true);
        } finally {
            setLoading(button, false);
        }
    }

    /** 기존 계획과 수정 요청을 보내 지정 구간의 대체 후보를 검색한다. */
    async function requestEditPreview(button) {
        const currentPlan = window.FLOWER_EDIT_PLAN;
        if (!currentPlan || typeof currentPlan !== 'object') {
            showStatus('기존 일정 데이터가 아직 연결되지 않았습니다. 서버에서 window.FLOWER_EDIT_PLAN에 선택한 계획의 JSON을 전달해야 합니다.', true);
            return;
        }
        const requestText = editRequest?.value.trim() || '';
        if (!requestText) {
            showStatus('어떤 부분을 어떻게 바꾸고 싶은지 입력해 주세요.', true);
            return;
        }

        setLoading(button, true);
        selectedCandidate = null;
        candidateArea.replaceChildren();
        showStatus('선택한 구간의 대체 여행지를 검색하고 있습니다. 나머지 일정은 유지됩니다.');
        try {
            const response = await fetch('/planner/edit/preview', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    edit_day: editDay?.value || '',
                    edit_request: requestText,
                    current_plan: currentPlan,
                    // destination 입력은 '강릉' 같은 시 단위일 수 있어 place_region 필터에 직접 넣지 않는다.
                    region: null
                })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || '부분 수정 후보 검색에 실패했습니다.');
            lastCandidates = data.replacement_candidates || [];
            const dayNumber = Number(String(editDay?.value || '').match(/\d+/)?.[0]);
            const daySchedules = (planData?.schedules || []).filter((item) => Number(item.schedule_day) === dayNumber);
            selectedScheduleCode = daySchedules.length === 1 ? Number(daySchedules[0].schedule_code) : null;
            renderCandidates(lastCandidates, daySchedules);
            showStatus(lastCandidates.length ? data.message : '조건에 맞는 대체 여행지를 찾지 못했습니다. 수정 요청을 조금 더 구체적으로 작성해 주세요.', !lastCandidates.length);
        } catch (error) {
            showStatus(error.message || '부분 수정 중 오류가 발생했습니다.', true);
        } finally {
            setLoading(button, false);
        }
    }

    /** 후보를 화면에 표시하고 사용자가 선택한 후보를 보관한다. */
    function renderCandidates(candidates, daySchedules = []) {
        candidateArea.replaceChildren();
        const heading = document.createElement('h3');
        heading.textContent = '선택 구간의 대체 후보';
        candidateArea.appendChild(heading);
        if (daySchedules.length > 1) {
            const label = document.createElement('label');
            label.textContent = '교체할 기존 일정';
            const select = document.createElement('select');
            select.id = 'edit-schedule-select';
            daySchedules.forEach((schedule) => {
                const option = document.createElement('option');
                option.value = String(schedule.schedule_code);
                option.textContent = `${schedule.schedule_order}번 · ${schedule.schedule_title || schedule.schedule_content || `장소 코드 ${schedule.place_code}`}`;
                select.appendChild(option);
            });
            selectedScheduleCode = Number(select.value);
            select.addEventListener('change', () => { selectedScheduleCode = Number(select.value); });
            label.appendChild(select);
            candidateArea.appendChild(label);
        } else if (daySchedules.length === 0 && planData) {
            const warning = document.createElement('p');
            warning.textContent = '선택한 날짜에 저장된 일정이 없습니다.';
            candidateArea.appendChild(warning);
        }
        candidates.forEach((place) => {
            const card = document.createElement('article');
            card.className = 'option-card';
            const title = document.createElement('h4');
            title.textContent = place.place_title || '이름 미상';
            const region = document.createElement('p');
            region.textContent = [place.place_region, place.place_address].filter(Boolean).join(' · ');
            const description = document.createElement('p');
            description.textContent = place.place_content || '';
            const choose = document.createElement('button');
            choose.type = 'button';
            choose.className = 'button button--primary';
            choose.textContent = '이 후보 선택';
            choose.addEventListener('click', () => {
                selectedCandidate = place;
                candidateArea.querySelectorAll('.option-card').forEach((item) => item.classList.remove('is-selected'));
                card.classList.add('is-selected');
                applyButton.hidden = false;
                showStatus(`${place.place_title}을(를) 수정 후보로 선택했습니다. 저장 버튼을 누르면 선택한 일정 한 건만 교체하고 변경 이력을 남깁니다.`);
            });
            card.append(title, region, description, choose);
            candidateArea.appendChild(card);
        });
        candidateArea.appendChild(applyButton);
        applyButton.hidden = true;
    }

    /** 선택한 여행지로 일정 한 건을 교체하고 travel_plan_history에 이력을 남긴다. */
    async function applySelectedCandidate() {
        const planCode = Number(planData?.plan?.plan_code);
        const placeCode = Number(selectedCandidate?.place_code);
        if (!planCode || !selectedScheduleCode || !placeCode) {
            showStatus('여행 계획, 교체할 기존 일정, 새 여행지 선택을 모두 확인해 주세요.', true);
            return;
        }
        applyButton.disabled = true;
        try {
            const response = await fetch('/planner/edit/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ plan_code: planCode, schedule_code: selectedScheduleCode, place_code: placeCode })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || '일정 수정 저장에 실패했습니다.');
            showStatus(`일정 수정이 저장되었습니다. 변경 이력 ${data.history_version}번으로 기록했습니다.`);
            await loadPlanFromUrl();
            applyButton.hidden = true;
        } catch (error) {
            showStatus(error.message || '일정 수정 저장 중 오류가 발생했습니다.', true);
        } finally {
            applyButton.disabled = false;
        }
    }

    /** 분석 결과를 기존 parsed-* 입력란에 표시한다. */
    function renderAnalysis(data) {
        setValue('parsed-destination', data.목적지 || '미정');
        setValue('parsed-duration', formatDuration(data.여행기간));
        setValue('parsed-style', Array.isArray(data.관심사) ? data.관심사.join(', ') : (data.관심사 || '미입력'));
        setValue('parsed-budget', data.예산?.금액 ?? '미정');
        setValue('parsed-date', data.여행시작일 || '');
        setValue('parsed-date-end', data.여행종료일 || '');
        setValue('parsed-people', data.여행인원 ?? '미정');
    }

    /** 기간 객체를 화면에 보여줄 문자열로 바꾼다. */
    function formatDuration(value) {
        if (!value || value.일 == null) return '미정';
        return value.박 == null ? `${value.일}일` : `${value.박}박 ${value.일}일`;
    }

    /** input/select는 value, 그 외 요소는 textContent로 값을 표시한다. */
    function setValue(id, value) {
        const element = document.getElementById(id);
        if (!element) return;
        if ('value' in element) element.value = value == null ? '' : String(value);
        else element.textContent = value == null ? '' : String(value);
    }

    /** 상태 안내 영역을 화면에 만든다. */
    function createStatusArea() {
        const element = document.createElement('p');
        element.className = 'message';
        element.setAttribute('role', 'status');
        element.setAttribute('aria-live', 'polite');
        document.querySelector('.service-page')?.appendChild(element);
        return element;
    }

    /** 대체 후보 표시 영역을 화면에 만든다. */
    function createCandidateArea() {
        const element = document.createElement('section');
        element.className = 'content-card';
        element.hidden = true;
        document.querySelector('.service-page')?.appendChild(element);
        return element;
    }

    /** 상태 문구와 오류 표시를 갱신한다. */
    function showStatus(message, isError = false) {
        status.textContent = message;
        status.dataset.state = isError ? 'error' : 'normal';
        candidateArea.hidden = candidateArea.childElementCount === 0;
    }

    /** 중복 요청을 막기 위해 버튼을 잠시 비활성화한다. */
    function setLoading(button, loading) {
        if (!button) return;
        button.disabled = loading;
        if (loading) button.dataset.previousText = button.textContent;
        else if (button.dataset.previousText) {
            button.textContent = button.dataset.previousText;
            delete button.dataset.previousText;
        }
    }

    // 외부 디버깅/후속 저장 연결에서 현재 선택된 후보를 확인할 수 있게 공개한다.
    window.FLOWER_EDIT_SELECTION = {
        get candidate() { return selectedCandidate; },
        get candidates() { return lastCandidates; }
    };
});
