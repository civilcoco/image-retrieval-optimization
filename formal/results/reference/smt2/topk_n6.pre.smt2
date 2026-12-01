; For any 6 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_6 () Int)
(declare-fun threshold_6 () Int)
(declare-fun d_6_5 () Int)
(declare-fun d_6_4 () Int)
(declare-fun d_6_3 () Int)
(declare-fun d_6_2 () Int)
(declare-fun d_6_1 () Int)
(declare-fun d_6_0 () Int)
(assert
 (>= k_6 1))
(assert
 (<= k_6 6))
(assert
 (let ((?x32412 (+ (ite (< d_6_0 threshold_6) 1 0) (ite (< d_6_1 threshold_6) 1 0) (ite (< d_6_2 threshold_6) 1 0) (ite (< d_6_3 threshold_6) 1 0) (ite (< d_6_4 threshold_6) 1 0) (ite (< d_6_5 threshold_6) 1 0))))
 (< ?x32412 k_6)))
(assert
 (let (($x33287 (= d_6_5 threshold_6)))
(let ((?x7448 (ite $x33287 1 0)))
(let (($x20462 (= d_6_4 threshold_6)))
(let ((?x30648 (ite $x20462 1 0)))
(let (($x33568 (= d_6_3 threshold_6)))
(let ((?x8281 (ite $x33568 1 0)))
(let (($x31527 (= d_6_2 threshold_6)))
(let ((?x31949 (ite $x31527 1 0)))
(let (($x32569 (= d_6_1 threshold_6)))
(let ((?x32624 (ite $x32569 1 0)))
(let (($x29148 (= d_6_0 threshold_6)))
(let ((?x17785 (ite $x29148 1 0)))
(let ((?x32412 (+ (ite (< d_6_0 threshold_6) 1 0) (ite (< d_6_1 threshold_6) 1 0) (ite (< d_6_2 threshold_6) 1 0) (ite (< d_6_3 threshold_6) 1 0) (ite (< d_6_4 threshold_6) 1 0) (ite (< d_6_5 threshold_6) 1 0))))
(<= k_6 (+ ?x32412 (+ ?x17785 ?x32624 ?x31949 ?x8281 ?x30648 ?x7448)))))))))))))))))
(check-sat)
