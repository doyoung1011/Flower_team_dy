// 관리자 여행지 상세 화면 이벤트 처리
// 공개/비공개 상태 변경 및 Elasticsearch 동기화 응답 처리
document.addEventListener('DOMContentLoaded', function() {

    const placeVisibility = document.querySelector('[data-action="place-visibility"]')
    const placeCode = document.querySelector('[data-action="place-code"]')

    placeVisibility.addEventListener('click',function(){

        if(!confirm('여행지 공개 여부를 변경하시겠습니까?')){
            return
        }

        const data = {
            'placeCode' : placeCode.value
        }

        const originalText = placeVisibility.textContent

        placeVisibility.disabled = true
        placeVisibility.textContent = '변경 처리 중...'

        fetch('/admin/travel/edit/private', {
            method: 'POST',
            headers: {
                'Content-type' : 'application/json'
            },
            body : JSON.stringify(data)
        }).then(function(response){
            return response.json().then(function(result){

                if(!response.ok) {
                    if (response.status == 422) {
                        placeVisibility.disabled = false
                        placeVisibility.textContent = originalText

                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error(result['detail'])
                }

                return result

            }).then(function(result){
                
                if(result['result'] == 'success'){
                    placeVisibility.textContent = '공개여부 변경 완료'

                    alert(result['msg'])
                    location.reload()
                }else if(result['result'] == 'partial') {
                    placeVisibility.textContent = '공개여부 변경 완료 (동기화 확인 필요)'

                    alert(result['msg'])
                    location.reload()
                }else if(result['result'] == 'fail'){
                    placeVisibility.disabled = false
                    placeVisibility.textContent = originalText

                    alert(result['msg'])
                }else{
                    throw new Error('공개여부 변경 상태를 확인해주세요.')
                }
            })
        }).catch(function(error){
            if(placeVisibility.disabled) {

                placeVisibility.textContent = '변경 상태 확인 필요'
            }
            console.log(error)
            alert(error.message)
        })

    })

})