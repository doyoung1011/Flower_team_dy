// 관리자 회원 상세 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const userState = document.querySelector('#user-state')
    const restrictionReason = document.querySelector('#restriction-reason')
    const saveUserState = document.querySelector('[data-action="save-user-state"]')
    const userCode = document.querySelector('[data-action="user-code"]')
    
    saveUserState.addEventListener('click', function(){
        const data = {
            'userState' : userState.value,
            'restrictionReason' : restrictionReason.value,
            'userCode' : userCode.value
        }

        fetch("/admin/members/detail/status", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            console.log(result)

            if(result['result'] == 'success') {
                alert('상태 변경이 정상적으로 완료되었습니다.')
                location.reload()
            } else {
                alert(result['message'])
            }
        })

    })

})