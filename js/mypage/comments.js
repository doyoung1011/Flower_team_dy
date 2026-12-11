// 내 댓글·답글 관리 화면 이벤트

// 댓글·답글 삭제 버튼
const deleteCommentButtons = document.querySelectorAll(
    '[data-action="delete-comment"]'
)

// 댓글·답글 삭제
for (let i = 0; i < deleteCommentButtons.length; i++) {
    deleteCommentButtons[i].addEventListener('click', function () {

        const boardType = this.dataset.boardType
        const boardCode = this.dataset.boardCode
        const commentCode = this.dataset.commentCode

        // 삭제 여부 확인
        const result = confirm('댓글 또는 답글을 삭제하시겠습니까?')

        if (result == false) {
            return
        }

        // 게시판 종류에 따라 삭제 주소 설정
        let deleteUrl = ''

        if (boardType == 'FREE') {
            deleteUrl = '/comment/delete'
        } else if (boardType == 'PLAN') {
            deleteUrl = '/plan/comment/cut'
        } else {
            return
        }

        // 서버로 보낼 데이터
        const formData = new FormData()

        formData.append('board_code', boardCode)
        formData.append('board_comment_code', commentCode)

        // 기존 게시판 댓글 삭제 기능 호출
        fetch(deleteUrl, {
            method: 'POST',
            body: formData
        }).then(function (response) {

            // 삭제 처리 후 현재 페이지 새로고침
            window.location.reload()

        }).catch(function (error) {
            console.error(error)
            alert('댓글 삭제 중 오류가 발생했습니다.')
        })
    })
}