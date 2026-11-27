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

    // console.log(start_date);
    start_date.value = `${year}-${month}-${date}`;


    start_date.addEventListener('change', function (event) {
        check_date(event);
    })

    end_date.addEventListener('change', function (event) {
        check_date(event);
    })

    people.addEventListener('input', () => {
        // console.log(people.value);
        if (people.value < 1) {
            alert('여행 인원은 최소 1명이어야 합니다.');
            people.value = 1;
            companions.value = '혼자';
        }
    })

    companions.addEventListener('change', () => {
        if (companions.value == '연인') {
            // alert('하 십련... 비틱을 쳐하네');
            people.value = 2;
        }
        if (companions.value == '혼자') {
            people.value = 1;
        }
    })

    analyBtn.addEventListener('click', () => {
        let input_flag = false;
        input_flag = chk_require();
        // console.log(input_flag);
        if (input_flag) {
            data_send();
        }
    })

    function check_date(event) {
        let date_split = event.target.value.split('-');
        if (date_split[0] < year || date_split[1] < month || date_split[2] < date) {
            alert("유효하지 않은 일자입니다.");
            event.target.value = `${year}-${month}-${date}`;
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
            alert('비어있는 필수 입력값이 있습니다.');
        } else {
            input_flag = true; // 모두 채워짐.
        }
        return input_flag;
    }

    async function data_send() {
        console.log("data_send 실행 성공");
        const not_readOnly = document.querySelectorAll('input:not([readonly])');
        const user_question = document.getElementById('natural-query');
        let input_data = {};
        for (let i = 0; i < not_readOnly.length; i++){
            input_data[not_readOnly[i].name] = not_readOnly[i].value;
        }
        input_data[user_question.name] = user_question.value;
        console.log(input_data);
        let response = await fetch('/planner/require/analy', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                // start_area: `${start_area.value}`,
                // end_area: `${end_area.value}`,
                // start_date: `${start_date.value}`,
                // end_date: `${end_date.value}`,
                // people: `${people.value}`
                input_data
            })


        })

        const data = await response.json();

    }

}

