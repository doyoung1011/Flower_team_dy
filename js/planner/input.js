/**
 * FLOWER AI 여행 플래너 입력 화면
 * 폼의 input/select/textarea를 수집하고 LangGraph 응답을 화면에 반영한다.
 */
window.addEventListener('DOMContentLoaded', () => {
    const $ = (selector) => document.querySelector(selector);
    const byId = (id) => document.getElementById(id);

    const startDate = byId('start-date');
    const endDate = byId('end-date');
    const people = byId('people');
    const companions = byId('companions');
    const naturalQuery = byId('natural-query');
    const destination = byId('destination');
    const destinationRecommendation = byId('destination-recommendation');
    const additionalAnswer = byId('additional-answer');

    const analyzeButton = $('[data-action="query-agent"]');
    const reanalyzeButton = $('[data-action="query-reanalyze"]');
    const generateButton = $('[data-action="generate-plan"]');
    const retryButton = $('[data-action="retry-plan"]');
    const analysisLoading = byId('planner-analysis-loading');
    const analysisLoadingText = byId('planner-analysis-loading-text');

    function setAnalysisLoading(loading, message) {
        if (analysisLoading) {
            analysisLoading.hidden = !loading;
            analysisLoading.setAttribute('aria-busy', String(loading));
        }
        if (analysisLoadingText && message) analysisLoadingText.textContent = message;
        if (loading) {
            if (analyzeButton) analyzeButton.disabled = true;
            if (retryButton) retryButton.disabled = true;
            if (reanalyzeButton) reanalyzeButton.disabled = true;
            if (generateButton) generateButton.disabled = true;
            return;
        }

        if (analyzeButton) analyzeButton.disabled = false;
        if (retryButton) retryButton.disabled = false;
        if (reanalyzeButton) reanalyzeButton.disabled = !(additionalAnswer?.value.trim());
        if (generateButton) {
            const review = latestResponse?.reviewer_node?.review_result;
            const options = latestResponse?.planner_node?.plan_options || [];
            generateButton.disabled = !(latestResponse?.condition_check === 'OK' && review?.passed && options.length);
        }
    }

    let latestQuestion = {};
    let latestResult = {};
    let requestInFlight = false;
    let latestResponse = null;
    let additionalAnswerHistory = [];

    // 결과 화면에서 조건을 수정하거나 맞춤 추천에서 특정 장소를 선택해 돌아오면
    // 사용자가 입력했던 값을 복원한다. 복원 후에도 모든 필드는 직접 수정할 수 있다.
    const queryParams = new URLSearchParams(window.location.search);
    const isNewForcedPlaceFlow = queryParams.has('place_code');
    // 결과 화면의 '여행 조건 수정'에서만 기존 조건을 복원한다.
    // 맞춤 추천의 '이 여행지로 일정 추천받기'는 새 여행이므로 이전 초안을 사용하지 않는다.
    const shouldRestoreDraft = queryParams.get('restore') === '1' && !isNewForcedPlaceFlow;
    const draftKey = 'flowerPlannerInputDraft';
    if (isNewForcedPlaceFlow) {
        try { sessionStorage.removeItem(draftKey); } catch (_) { /* 새 입력 화면은 계속 표시한다. */ }
    }
    function saveFormDraft() {
        const draft = {};
        document.querySelectorAll('input[name], select[name], textarea[name]').forEach((element) => {
            if (!element.name || element.readOnly || element.type === 'button' || element.type === 'submit' || element.type === 'file') return;
            draft[element.name] = element.type === 'checkbox' ? element.checked : element.value;
        });
        try { sessionStorage.setItem(draftKey, JSON.stringify(draft)); } catch (_) { /* 저장 공간이 없으면 현재 화면 입력을 유지한다. */ }
    }
    function restoreFormDraft() {
        if (!shouldRestoreDraft) return;
        try {
            const draft = JSON.parse(sessionStorage.getItem(draftKey) || '{}');
            Object.entries(draft).forEach(([name, value]) => {
                const elements = document.querySelectorAll(`[name="${CSS.escape(name)}"]`);
                elements.forEach((element) => {
                    if (element.readOnly || element.name === 'place_code') return;
                    if (element.type === 'checkbox') element.checked = Boolean(value);
                    else if (element.type === 'radio') element.checked = element.value === String(value);
                    else element.value = value ?? '';
                });
            });
        } catch (error) { console.warn('여행 조건 복원 실패:', error); }
    }
    restoreFormDraft();
    document.addEventListener('input', saveFormDraft);
    document.addEventListener('change', saveFormDraft);

    if (reanalyzeButton) reanalyzeButton.disabled = true;

    if (destinationRecommendation && destination) {
        const syncDestinationMode = () => {
            destination.disabled = destinationRecommendation.checked;
            if (destinationRecommendation.checked) destination.value = '';
        };
        destinationRecommendation.addEventListener('change', syncDestinationMode);
        syncDestinationMode();
    }
    const questionPanel = $('.question-bubble')?.parentElement;
    if (questionPanel) questionPanel.hidden = true;

    // 시작일은 비어 있을 때만 오늘 날짜로 초기화한다.
    const today = new Date();
    const todayString = [
        today.getFullYear(),
        String(today.getMonth() + 1).padStart(2, '0'),
        String(today.getDate()).padStart(2, '0')
    ].join('-');
    if (startDate && !startDate.value) startDate.value = todayString;

    if (startDate) startDate.min = startDate?.value || todayString;

    if (endDate && !endDate.value) endDate.min = startDate?.value || todayString;
    if (startDate) {
        startDate.addEventListener('change', () => {
            if (endDate) {
                endDate.min = startDate.value;
                if (endDate.value && endDate.value < startDate.value) {
                    endDate.value = startDate.value;
                }
            }
        });
    }

    if (people) {
        people.addEventListener('change', () => {
            const count = Number(people.value);
            if (people.value && (!Number.isInteger(count) || count < 1)) {
                alert('여행 인원은 1명 이상의 정수로 입력해 주세요.');
                people.value = '1';
            }
            if (Number(people.value) === 1 && companions) companions.value = '혼자';
        });
    }

    if (companions) {
        companions.addEventListener('change', () => {
            if (companions.value === '혼자') people.value = '1';
            if (companions.value === '연인') people.value = '2';
        });
    }

    // 분석 버튼은 필수값이 부족해도 호출한다. 서버가 누락 조건을 판단해 질문한다.
    analyzeButton?.addEventListener('click', () => dataSend());
    retryButton?.addEventListener('click', () => dataSend());

    additionalAnswer?.addEventListener('input', () => {
        if (reanalyzeButton) reanalyzeButton.disabled = !additionalAnswer.value.trim();
    });
    reanalyzeButton?.addEventListener('click', () => additionalData());

    generateButton?.addEventListener('click', () => {
        const review = latestResponse?.reviewer_node?.review_result;
        const options = latestResponse?.planner_node?.plan_options || [];
        if (!review?.passed || !options.length) {
            alert('일정 초안 검토가 완료되지 않았습니다. 조건 분석 결과와 검색 결과를 확인해 주세요.');
            return;
        }
        try {
            sessionStorage.setItem('flowerPlannerResult', JSON.stringify(latestResponse));
            window.location.href = '/planner/result';
        } catch (error) {
            console.error('일정 결과를 브라우저에 저장하지 못했습니다.', error);
            alert('결과 화면으로 이동하지 못했습니다. 브라우저 저장 공간을 확인해 주세요.');
        }
    });

    function collectFormData() {
        const data = {};

        // input뿐 아니라 select와 textarea도 수집한다.
        document.querySelectorAll('input[name], select[name], textarea[name]').forEach((element) => {
            const name = element.name;
            if (!name || element.disabled || element.readOnly) return;
            if (name === 'additional_answer' || name.startsWith('parsed_')) return;
            if (element.closest('[hidden]')) return;
            if (element.type === 'button' || element.type === 'submit' || element.type === 'reset' || element.type === 'file') return;

            if (element.type === 'checkbox') {
                data[name] = element.checked;
                return;
            }
            if (element.type === 'radio') {
                if (element.checked) data[name] = element.value;
                return;
            }
            data[name] = element.value.trim();
        });

        // 체크박스가 DOM에서 빠지거나 이름이 변경되어도 기본값을 명시한다.
        data.include_transport = Boolean($('input[name="include_transport"]')?.checked);
        data.include_accommodation = Boolean($('input[name="include_accommodation"]')?.checked);

        return data;
    }

    async function dataSend() {
        if (requestInFlight) return;
        requestInFlight = true;
        setAnalysisLoading(true, '여행 조건을 분석하고 적합한 여행지를 찾고 있습니다. 잠시만 기다려 주세요.');
        if (analyzeButton) analyzeButton.disabled = true;
        if (retryButton) retryButton.disabled = true;
        if (generateButton) generateButton.disabled = true;

        const question = collectFormData();
        saveFormDraft();
        latestQuestion = question;
        latestResult = {};
        latestResponse = null;
        additionalAnswerHistory = [];

        const payload = {
            question,
            condition_check: 'NO',
            additional_check: 'NO',
            result: {},
            additional_query: { '질문': [] }
        };

        console.log('data_send 실행 성공');
        console.log('전송 payload:', payload);

        try {
            const response = await fetch('/planner/langgraph_test', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            if (!response.ok) {
                const detail = await response.json().catch(() => ({}));
                throw new Error(detail.detail || `HTTP 오류: ${response.status}`);
            }

            const data = await response.json();
            latestResponse = data;
            const queryOutput = data.query_node || {};
            const parsedData = queryOutput.result;

            if (!parsedData?.분석결과) {
                throw new Error('서버 응답에 query_node.result.분석결과가 없습니다.');
            }

            latestResult = parsedData;
            renderAnalysis(parsedData);
            renderAdditionalQuestions(data);

            console.log('전체 응답:', data);
            console.log('ML 상태:', data.ml_node?.ml_status ?? data.ml_input_node?.ml_status ?? '미실행');
            console.log('ML 경고:', data.ml_input_node?.ml_warning ?? '없음');
            console.log('검색 상태:', data.search_handoff_node?.search_status ?? '미실행');
            console.log('검색 후보:', data.search_handoff_node?.place_candidates?.length ?? 0);
            console.log('목적지 미정 시 추천 지역:', data.region_recommendation_node?.region_recommendations ?? []);
            console.log('날씨 상태:', data.weather_handoff_node?.weather_status ?? '미실행');
            console.log('일정 초안:', data.planner_node?.plan_options?.length ?? 0);
            console.log('검토 결과:', data.reviewer_node?.review_result ?? '미실행');

            const isOk = data.condition_check === 'OK';
            const passed = Boolean(data.reviewer_node?.review_result?.passed);
            if (generateButton) generateButton.disabled = !(isOk && passed);
            if (retryButton) retryButton.disabled = false;
        } catch (error) {
            console.error('여행 조건 분석 실패:', error);
            alert(`여행 조건 분석 중 오류가 발생했습니다.\n${error.message}`);
            renderAdditionalQuestions({});
        } finally {
            requestInFlight = false;
            setAnalysisLoading(false);
        }
    }

    function renderAnalysis(data) {
        const analysis = data?.분석결과 || {};
        const duration = analysis.여행기간 || {};
        const budget = analysis.예산 || {};

        const destination = byId('parsed-destination');
        const durationInput = byId('parsed-duration');
        const style = byId('parsed-style');
        const budgetInput = byId('parsed-budget');
        const start = byId('parsed-date');
        const end = byId('parsed-date-end');
        const peopleInput = byId('parsed-people');

        if (destination) destination.value = analysis.목적지 || '미정';
        if (durationInput) {
            durationInput.value = duration.일 === 1
                ? '당일치기'
                : (duration.박 !== '미정' && duration.일 !== '미정' ? `${duration.박}박 ${duration.일}일` : '미정');
        }
        if (style) {
            const interests = analysis.관심사;
            style.value = Array.isArray(interests) ? interests.join(', ') : (interests || '미입력');
        }

        if (budgetInput) {
            const amount = budget.금액;
            const currency = budget.단위;
            const basis = budget.기준 && budget.기준 !== '미정' ? ` · ${budget.기준}` : '';
            if (amount === undefined || amount === null || amount === '미정') {
                budgetInput.value = '미정';
            } else {
                const formattedAmount = Number.isFinite(Number(amount))
                    ? Number(amount).toLocaleString('ko-KR')
                    : String(amount);
                budgetInput.value = `${formattedAmount} ${currency || ''}${basis}`.trim();
            }
        }

        if (start) start.value = isDateValue(analysis.여행시작일) ? analysis.여행시작일 : '';
        if (end) end.value = isDateValue(analysis.여행종료일) ? analysis.여행종료일 : '';
        if (peopleInput) peopleInput.value = analysis.여행인원 && analysis.여행인원 !== '미정' ? analysis.여행인원 : '';
    }

    function isDateValue(value) {
        return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value);
    }

    function renderAdditionalQuestions(data) {
        const questionDiv = $('.question-bubble');
        if (!questionDiv) return;

        const questionNode = data.additional_query || {};
        const questions = questionNode.질문
            || questionNode.result?.result?.질문
            || [];

        if (!Array.isArray(questions) || questions.length === 0) {
            questionDiv.parentElement.hidden = true;
            questionDiv.replaceChildren();
            if (reanalyzeButton) reanalyzeButton.disabled = true;
            return;
        }

        questionDiv.parentElement.hidden = false;
        const title = document.createElement('strong');
        title.textContent = '조건 미확인/모호한 조건 · 추가 질문';
        const list = document.createElement('ul');
        questions.forEach((question) => {
            const item = document.createElement('li');
            item.textContent = String(question);
            list.appendChild(item);
        });
        questionDiv.replaceChildren(title, list);
        if (reanalyzeButton) reanalyzeButton.disabled = true;
    }

    async function additionalData() {
        if (requestInFlight) return;
        const answer = additionalAnswer?.value.trim() || '';
        if (!answer) {
            alert('추가 답변을 입력해 주세요.');
            return;
        }

        requestInFlight = true;
        setAnalysisLoading(true, '추가 답변을 반영해 여행 조건을 다시 분석하고 있습니다.');
        if (reanalyzeButton) reanalyzeButton.disabled = true;
        // 분석 이후 기본 입력이 바뀌었을 수 있으므로 현재 폼을 기준으로 다시 보낸다.
        latestQuestion = collectFormData();
        additionalAnswerHistory.push(answer);
        try {
            const response = await fetch('/planner/additional_data', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question: latestQuestion,
                    result: latestResult,
                    // 여러 차례 추가 질문이 발생해도 앞서 답한 내용이 사라지지 않도록 누적한다.
                    additional_query: additionalAnswerHistory.join('\n')
                })
            });
            if (!response.ok) {
                const detail = await response.json().catch(() => ({}));
                throw new Error(detail.detail || `HTTP 오류: ${response.status}`);
            }
            const data = await response.json();
            latestResponse = data;
            const parsedData = data.query_node?.result;
            if (!parsedData?.분석결과) throw new Error('재분석 결과 형식이 올바르지 않습니다.');

            latestResult = parsedData;
            renderAnalysis(parsedData);
            renderAdditionalQuestions(data);
            console.log('추가 답변 재분석 응답:', data);
            if (additionalAnswer) additionalAnswer.value = '';
            if (reanalyzeButton) reanalyzeButton.disabled = true;
            if (data.condition_check === 'OK') additionalAnswerHistory = [];
            if (generateButton) {
                generateButton.disabled = !(
                    data.condition_check === 'OK'
                    && data.reviewer_node?.review_result?.passed
                );
            }
        } catch (error) {
            console.error('추가 답변 반영 실패:', error);
            alert(`추가 답변 반영 중 오류가 발생했습니다.\n${error.message}`);
            additionalAnswerHistory.pop();
            if (reanalyzeButton) reanalyzeButton.disabled = false;
        } finally {
            requestInFlight = false;
            setAnalysisLoading(false);
        }
    }
});
