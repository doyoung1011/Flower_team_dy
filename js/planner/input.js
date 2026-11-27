// AI 여행 플래너 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
window.onload = () => {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const date = String(now.getDate()).padStart(2, '0');

    const start_date = document.getElementById('start-date');
    const end_date = document.getElementById('end-date');
    const people = document.getElementById('people');
    const companions = document.getElementById('companions');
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
        if (people.value < 1){
            alert('여행 인원은 최소 1명이어야 합니다.');
            people.value = 1;
            companions.value = '혼자';
        }
    })

    companions.addEventListener('change', ()=>{
        if (companions.value == '연인'){
            // alert('하 십련... 비틱을 쳐하네');
            people.value = 2;
        }
    })

    function check_date(event) {
        let date_split = event.target.value.split('-');
        if (date_split[0] < year || date_split[1] < month || date_split[2] < date) {
            alert("유효하지 않은 일자입니다.");
            event.target.value = `${year}-${month}-${date}`;
        }

    }

}

