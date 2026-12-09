document.addEventListener('DOMContentLoaded', function() {

    const userState = document.querySelector('#user-state')
    const restrictionReason = document.querySelector('#restriction-reason')
    const saveUserState = document.querySelector('[data-action="save-user-state"]')
    const userCode = document.querySelector('[data-action="user-code"]')
    
    saveUserState.addEventListener('click', function(){

        // 1. 허용되는 회원 상태 목록 선언
        // 정상, 이용 제한
        const statusTypes = ['정상', '이용 제한']

        // 2. 선택된 상태가 허용 목록에 없는 경우
        if (!statusTypes.includes(userState.value)) {
            alert('회원 이용 상태를 선택해 주세요.')
            return
        }

        // 3. 상태 변경 사유가 공백 또는 빈 문자열인 경우
        if(!restrictionReason.value.trim()){
            alert('상태 변경 사유를 입력해 주세요.')
            restrictionReason.focus()
            return
        }
    
        // 1. confirm()을 활용하여 상태 변경 여부 확인
        // 2. 취소를 선택한 경우 return
        if(!confirm('회원 이용 상태를 변경하시겠습니까?')) {
            return
        }

        // 1. 기존 버튼 문구 저장
        let originalText = saveUserState.textContent

        // 2. 저장 버튼 비활성화
        saveUserState.disabled = true

        // 3. 버튼 문구 변경
        saveUserState.textContent = '변경 처리 중...'

        const data = {
            'userState' : userState.value,
            'restrictionReason' : restrictionReason.value.trim(),
            'userCode' : userCode.value
        }

        fetch("/admin/members/detail/status", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){

            if(!response.ok) {
                throw new Error('회원 상태 변경 요청 중 오류가 발생했습니다.')
            }

            return response.json()
        }).then(function(result){
            console.log(result)

            if(result['result'] == 'success') {
                alert('상태 변경이 정상적으로 완료되었습니다.')
                location.reload()
            } else {
                alert(result['msg'])
            }
        }).catch(function(error){

            // 4. 오류 로그 출력
            console.error('오류 : ', error)

            // 5. 오류 안내 alert
            alert('회원 상태 변경 중 오류가 발생했습니다.\n다시 시도해주세요.')

        }).finally(function(){

            // 6. 저장 버튼 활성화
            saveUserState.disabled = false

            // 7. 기존 버튼 문구 복구
            saveUserState.textContent = originalText

        })
    })
})