// 관리자 신고 상세 화면 이벤트 처리
// 선택한 신고의 처리 상태 변경 및 API 요청
document.addEventListener('DOMContentLoaded', function() {

    const readyPost = document.querySelector('[data-action="ready-post"]')
    const reportCode = document.querySelector('[data-action="report-code"]') 
    const donePost = document.querySelector('[data-action="done-post"]')

    readyPost.addEventListener('click',function(){

        const data = {
            'reportCode' : reportCode.value
        }

        readyPost.disabled = true
        donePost.disabled = true

        fetch('/admin/reports/status', {
            method: 'POST',
            headers : {
                'Content-type': 'application/json'
            },
            body: JSON.stringify(data)
        }).then(function(response){
            
            if(!response.ok) {
                if (response.status == 422) {
                    throw new Error('다시 시도해주세요.')
                }

                throw new Error('HTTP 오류 : ' + response.status)
            }

            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('처리 전으로 변경되었습니다.')
                location.reload()
            }else{
                alert(result['msg'])
            }
        }).catch(function(error){
            console.error(error)
            alert('신고 처리 상태 변경 중 오류가 발생했습니다. 다시 시도해주세요.')
        }).finally(function(){
            readyPost.disabled = false
            donePost.disabled = false
        })
    })

    donePost.addEventListener('click',function(){

        const data = {
            'reportCode' : reportCode.value
        }

        readyPost.disabled = true
        donePost.disabled = true

        fetch('/admin/reports/after', {
            method: 'POST',
            headers : {
                'Content-type': 'application/json'
            },
            body: JSON.stringify(data)
        }).then(function(response){
            if(!response.ok) {
                if (response.status == 422) {
                    throw new Error('다시 시도해주세요.')
                }

                throw new Error('HTTP 오류 : ' + response.status)
            }

            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('처리 완료로 변경되었습니다.')
                location.reload()
            }else{
                alert(result['msg'])
            }
        }).catch(function(error){
            console.error(error)
            alert('신고 처리 상태 변경 중 오류가 발생했습니다. 다시 시도해주세요.')
        }).finally(function(){
            readyPost.disabled = false
            donePost.disabled = false
        })
    })

})