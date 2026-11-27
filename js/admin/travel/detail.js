// 관리자 여행지 상세 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function() {

    const placeVisibility = document.querySelector('[data-action="place-visibility"]')
    const placeCode = document.querySelector('[data-action="place-code"]')

    placeVisibility.addEventListener('click',function(){

        const data = {
            'placeCode' : placeCode.value
        }

        fetch('/admin/travel/edit/private', {
            method: 'POST',
            headers: {
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            
            if(result['result'] == 'success'){
                alert(result['msg'])
                location.reload()
            }
        })

    })

})