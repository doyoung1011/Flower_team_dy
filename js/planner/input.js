// AI 여행 플래너 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
window.onload = () => {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const date = String(now.getDate()).padStart(2, '0');

    const start_date = document.getElementById('start-date'); // 여행 시작일
    const end_date = document.getElementById('end-date');     // 여행 종료일
    const people = document.getElementById('people');         // 여행 인원
    const companions = document.getElementById('companions'); // 동행자

    const start_area = document.getElementById('origin'); // 출발지
    const end_area = document.getElementById('destination'); // 도착지

    const analyBtn = document.querySelector('[data-action="query-agent"]');

    const additional_query = document.getElementById('additional-answer');
    const query_reanalyze = document.querySelector('[data-action="query-reanalyze"]');
    query_reanalyze.disabled = true;

    let result;

    // console.log(start_date);
    start_date.value = `${year}-${month}-${date}`;


    start_date.addEventListener('change', function (event) {
        check_date(event);
    })

    end_date.addEventListener('change', function (event) {
        check_date(event);
    })

    people.addEventListener('input', () => {
        if (people.value < 1) {
            alert('여행 인원은 최소 1명이어야 합니다.');
            people.value = 1;
            companions.value = '혼자';
        } else if (people.value == 1) {
            companions.value = '혼자';
        }
    })

    companions.addEventListener('change', () => {
        if (companions.value == '연인') {
            people.value = 2;
        }
        if (companions.value == '혼자') {
            people.value = 1;
        }
    })

    analyBtn.addEventListener('click', () => {
        let input_flag = false;
        input_flag = chk_require();
        data_send();
        // if (input_flag) {
        //     data_send();
        // }
    })

    additional_query.addEventListener('input', () => {
        query_reanalyze.disabled = false;
    })

    query_reanalyze.addEventListener('click', () => {
        additional_data();
    })


    function check_date(event) {
        let date_split = event.target.value.split('-');
        if (date_split[0] < year || date_split[1] < month || date_split[2] < date) {
            alert("유효하지 않은 일자입니다.");
            event.target.value = `${year}-${month}-${date}`;
        }
        if (end_date.value < start_date.value) {
            alert("도착일자가 출발일자 이전일 순 없습니다.");
            end_date.value = start_date.value;
        }

    }

    function chk_require() {
        let name_list = [];
        let chk_name = ['origin', 'destination', 'start_date', 'end_date', 'people'];
        let input_flag = false;

        if (start_area.value.trim() != '') {
            name_list.push(start_area.name);
        }
        if (end_area.value.trim() != '') {
            name_list.push(end_area.name);
        }
        if (start_date.value.trim() != '') {
            name_list.push(start_date.name);
        }
        if (end_date.value.trim() != '') {
            name_list.push(end_date.name);
        }
        if (people.value.trim() != '') {
            name_list.push(people.name);
        }

        if (name_list.length < 5) {
            for (let name in chk_name) {
                // console.log(chk_name[name]);
                if (!name_list.includes(chk_name[name])) {
                    // console.log('비어있는 필드명:',chk_name[name]);
                }
            }
            // alert('비어있는 필수 입력값이 있습니다.');
        } else {
            input_flag = true; // 모두 채워짐.
        }
        return input_flag;
    }

    async function data_send() {
        console.log("data_send 실행 성공");
        const not_readOnly = document.querySelectorAll('input:not([readonly])');
        const user_question = document.getElementById('natural-query');
        const include_accommodation_cost = document.querySelector('input[name="include_accommodation"]'); // 숙박비 포함 여부
        const include_transport_cost = document.querySelector('input[name="include_transport"]'); // 교통비 포함 여부
        let input_data = {};
        let query_flag = false;

        for (let i = 0; i < not_readOnly.length; i++) {
            input_data[not_readOnly[i].name] = not_readOnly[i].value;
        }
        if (!include_accommodation_cost.checked) {
            delete input_data.include_accommodation;
        }
        if (!include_transport_cost.checked) {
            delete input_data.include_transport;
        }

        query_flag = check_query();
        if (query_flag) {
            input_data[user_question.name] = user_question.value;
        }

        const payload = {
            question: input_data,
            condition_check: 'NO',
            additional_check: 'NO',
            result: {},
            additional_query: {'질문':[]},
            // additional_answer: []
        }

        // console.log(input_data);
        let response = await fetch('/planner/langgraph_test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            // body: JSON.stringify({
            //     // start_area: `${start_area.value}`,
            //     // end_area: `${end_area.value}`,
            //     // start_date: `${start_date.value}`,
            //     // end_date: `${end_date.value}`,
            //     // people: `${people.value}`
            //     input_data
            // })
            body: JSON.stringify(payload)

        })
            .then((res) => {
                if (!res.ok) throw new Error(`HTTP 오류: ${res.status}`);
                return res.json();
            }).then((data) => {
                console.log("data : ", data);
                console.log("typeof(data) : ", typeof (data));

                //     console.log("data.content : ",data.content);
                // //     console.log("data.result : ", `{${data.result}}`);

                if (data['query_node'] == undefined){
                    const parsed_data = data['addtional_query']['result'];
                } else {
                    const parsed_data = data['query_node']['result'];
                }    

                // console.log("응답:", parsed_data);
                // console.log("분석결과:", parsed_data['분석결과']);
                //     console.log("typeof(분석결과):", typeof(parsed_data['분석결과']));
                //     console.log("typeof(parsed_data):", typeof(parsed_data));
                //     console.log("여행시작일:", data['분석결과']['여행시작일']);
                //     console.log("여행종료일:", data['분석결과']['여행종료일']);
                //     console.log("여행기간:", data['분석결과']['여행기간']);
                //     console.log("여행인원:", data['분석결과']['여행인원']);
                //     console.log("추가질문:", data['질문']);
                set_analy_condition(parsed_data);
                additional_question(parsed_data);
            }).catch((err) => console.error("실패:", err));

        // const data = await response.json();
        // const parsed_result = JSON.parse(data);
        // console.log('data : ', data);
        // console.log('typeof(data) : ', typeof(data));
        // console.log('data.result : ', data.result);
        // console.log('parsed_result : ', parsed_result);
        // console.log('parsed_result.result : ', parsed_result.result);

        // console.log('result:', result);

        // console.log('result["분석결과"]:', parsed_result.result["분석결과"]);
        // console.log('result["질문"]:', parsed_result.result['질문']);

        // set_analy_condition();

        // additional_question();

        async function set_analy_condition(data) {
            const analy_end_area = document.getElementById('parsed-destination');
            const analy_duration = document.getElementById('parsed-duration');
            const analy_style = document.getElementById('parsed-style');
            const analy_budget = document.getElementById('parsed-budget');
            const analy_start_date = document.getElementById('parsed-date');
            const analy_end_date = document.getElementById('parsed-date-end');
            const analy_people = document.getElementById('parsed-people');

            if (data['분석결과']['목적지'] == undefined) {
                analy_end_area.value = '미정';
            } else {
                analy_end_area.value = data['분석결과']['목적지'];
            }

            if (data['분석결과']['여행기간']['일'] == 1) {
                analy_duration.value = '당일치기';
            }
            else if ((!data['분석결과']['여행기간']['박'] || !data['분석결과']['여행기간']['일']) || data['분석결과']['여행기간']['박'] == '미정' || data['분석결과']['여행기간']['일'] == '미정') {
                analy_duration.value = '미정';
            }
            else {
                analy_duration.value = `${data['분석결과']['여행기간']['박']}박 ${data['분석결과']['여행기간']['일']}일`;
            }
            if (data['분석결과']['여행취향'] == []) {
                analy_style.value = '미입력';
            }
            else if (data['분석결과']['여행취향'] == undefined) {
                analy_style.value = '미입력';
            }
            else {
                analy_style.value = data['분석결과']['여행취향'];
            }
            if (!data['분석결과']['예산']['금액'] || !data['분석결과']['예산']['단위'] || data['분석결과']['예산']['금액'] == '미정') {
                analy_budget.value = '미정';
            }else {
                analy_budget.value = `${data['분석결과']['예산']['금액']}${data['분석결과']['예산']['단위']}`;
            }
            analy_start_date.value = data['분석결과']['여행시작일'];
            analy_end_date.value = data['분석결과']['여행종료일'];
            analy_people.value = data['분석결과']['여행인원'];

        }

        async function additional_question(data) {
            const question_div = document.querySelector('div .question-bubble');
            let question_line = '';
            question_div.parentNode.hidden = false;
            if (data['condition_check'] == 'OK' || !data["질문"].length) {
                question_div.parentNode.hidden = true;
            } else {
                for (i in data["질문"]) {
                    question_line += `<li>${data["질문"][i]}</li>`;
                }
                question_div.innerHTML = `
                <strong> 조건 미확인/모호한 조건 · 추가 질문</strong >
                    <ul>
                        ${question_line}
                    </ul>
            `;
            }

        }

        function check_query() {
            if (user_question.value.trim() != '') {
                query_flag = true;
                return query_flag;
            }
        }

    }

    async function additional_data() {
        console.log('additional_question 실행 성공');
        let response = await fetch('/planner/additional_data', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                result,
                additional_query: `${additional_query.value}`
            })
        })
        const data = await response.json();
        inte_result = JSON.parse(data);

        console.log(data);
        console.log(inte_result);
    }

}

