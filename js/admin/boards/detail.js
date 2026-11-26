// 관리자 게시글·신고 상세 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const readyPost = document.querySelector('[data-action="ready-post"]')
    const reportCode = document.querySelector('[data-action="report-code"]') 
    const donePost = document.querySelector('[data-action="done-post"]')

    readyPost.addEventListener('click',function(){

        const data = {
            'reportCode' : reportCode.value
        }

        fetch('/admin/reports/status', {
            method: 'POST',
            headers : {
                'Content-type': 'application/json'
            },
            body: JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('처리 전으로 변경되었습니다.')
                location.reload()
            }else{
                alert(result['message'])
            }
        })
    })

    donePost.addEventListener('click',function(){

        const data = {
            'reportCode' : reportCode.value
        }

        fetch('/admin/reports/after', {
            method: 'POST',
            headers : {
                'Content-type': 'application/json'
            },
            body: JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){

            if(result['result'] == 'success'){
                alert('처리 완료로 변경되었습니다.')
                location.reload()
            }else{
                alert(result['message'])
            }
        })
    })

})