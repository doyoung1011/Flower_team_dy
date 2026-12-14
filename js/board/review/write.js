// // 여행 후기 작성 화면 이벤트 연결 예정
// // 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.

// document.addEventListener('DOMContentLoaded',function(){
// // 임시 저장 패치 슈웃~

// // 임시 저장일 떄 가져올거 목록들 
// /*
// 제목,본문,공개 여부에 있는 값을 가져오면 됨
// */
// const postTitle=document.querySelector('#post-title')
// const postContent = document.querySelector("#post-content");
// const visibility = document.querySelector("#visibility");


// const rating=document.querySelector('#rating')

// // 임시 저장 버튼을 누르면 지금 쓰고 있던게 임시저장됩니다.
// // 지금은 임시 저장이 되는지 까지만 해보기
// const saveDraft=document.querySelector('[data-action="save-draft"]')

// let result= event.querySelector('[data-action="save-draft"]')
// saveDraft.addEventListener('click',function(){
//     console.log('target: ',result )
// })


// // 그거랑 임시 저장 목록같은것도 가져와야함
// })



// 여행 후기 작성 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.addEventListener('DOMContentLoaded', function () {


    const postTitle = document.querySelector('#post-title')
    const postContent = document.querySelector("#post-content");
    const visibility = document.querySelector("#visibility");


    const rating = document.querySelector('#rating')

    // 임시 저장 버튼을 누르면 지금 쓰고 있던게 임시저장됩니다.
    // 지금은 임시 저장이 되는지 까지만 해보기
    const saveDraft = document.querySelector('[data-action="save-draft"]')

    // let result= event.querySelector('[data-action="save-draft"]')
    saveDraft.addEventListener('click', async function () {

        console.log('target: ', saveDraft)
        console.log('postTitle: ', postTitle.value)
        console.log('postContent: ', postContent.value)
        console.log('visibility: ', visibility.value)
        console.log('rating: ', rating.value)
        console.log('--------------------------')

        const data = {
            board_title: postTitle.value,
            board_content: postContent.value,
            board_private: visibility.value,
            board_rating: rating.value
        }

        try {
            const response = await fetch('/review/draft', {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(data),
            });
            const reuslt = await response.json()

            if (reuslt.result == 'success') {
                alert("임시 저장 성공")
            }
            else {
                alert("임시 저장 실패")
            }
            // location.href = "/board/free";


        }
        catch (error) {
            console.log("임시저장 오류", error)
            alert("임시 저장 중 오류가 발생한듯 합니다")
        }
    })
    

    // 완료한 내 여행 선택했을 때 값을 가져오기 
    const selectPlan = document.querySelector('#completed-plan')
    // 값을 바꿨을때 selectPlan에 있는 값 가져오기!
    selectPlan.addEventListener('change', function(){
        let selectValue = selectPlan.value

        console.log(selectValue)

        window.location.href = '/board/reviews/write?plan_code=' + selectValue
        
    })

    // 이제는 임시저장 한거를 불러오는 것도 수행해야함



   

    
    

    


})


