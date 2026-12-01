; For any 3 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_3 () Int)
(declare-fun threshold_3 () Int)
(declare-fun d_3_2 () Int)
(declare-fun d_3_1 () Int)
(declare-fun d_3_0 () Int)
(assert
 (>= k_3 1))
(assert
 (<= k_3 3))
(assert
 (let ((?x30793 (+ (ite (< d_3_0 threshold_3) 1 0) (ite (< d_3_1 threshold_3) 1 0) (ite (< d_3_2 threshold_3) 1 0))))
 (< ?x30793 k_3)))
(assert
 (let (($x30648 (= d_3_2 threshold_3)))
(let ((?x32866 (ite $x30648 1 0)))
(let (($x28507 (= d_3_1 threshold_3)))
(let ((?x29503 (ite $x28507 1 0)))
(let (($x25377 (= d_3_0 threshold_3)))
(let ((?x31730 (ite $x25377 1 0)))
(let ((?x30793 (+ (ite (< d_3_0 threshold_3) 1 0) (ite (< d_3_1 threshold_3) 1 0) (ite (< d_3_2 threshold_3) 1 0))))
(<= k_3 (+ ?x30793 (+ ?x31730 ?x29503 ?x32866)))))))))))
(check-sat)
