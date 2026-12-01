; For any 7 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_7 () Int)
(declare-fun threshold_7 () Int)
(declare-fun d_7_6 () Int)
(declare-fun d_7_5 () Int)
(declare-fun d_7_4 () Int)
(declare-fun d_7_3 () Int)
(declare-fun d_7_2 () Int)
(declare-fun d_7_1 () Int)
(declare-fun d_7_0 () Int)
(assert
 (>= k_7 1))
(assert
 (<= k_7 7))
(assert
 (let ((?x33807 (+ (ite (< d_7_0 threshold_7) 1 0) (ite (< d_7_1 threshold_7) 1 0) (ite (< d_7_2 threshold_7) 1 0) (ite (< d_7_3 threshold_7) 1 0) (ite (< d_7_4 threshold_7) 1 0) (ite (< d_7_5 threshold_7) 1 0) (ite (< d_7_6 threshold_7) 1 0))))
 (< ?x33807 k_7)))
(assert
 (let (($x33348 (= d_7_6 threshold_7)))
(let ((?x25389 (ite $x33348 1 0)))
(let (($x34769 (= d_7_5 threshold_7)))
(let ((?x734 (ite $x34769 1 0)))
(let (($x8457 (= d_7_4 threshold_7)))
(let ((?x33817 (ite $x8457 1 0)))
(let (($x27533 (= d_7_3 threshold_7)))
(let ((?x12385 (ite $x27533 1 0)))
(let (($x26166 (= d_7_2 threshold_7)))
(let ((?x32955 (ite $x26166 1 0)))
(let (($x33853 (= d_7_1 threshold_7)))
(let ((?x9725 (ite $x33853 1 0)))
(let (($x26883 (= d_7_0 threshold_7)))
(let ((?x20740 (ite $x26883 1 0)))
(let ((?x33807 (+ (ite (< d_7_0 threshold_7) 1 0) (ite (< d_7_1 threshold_7) 1 0) (ite (< d_7_2 threshold_7) 1 0) (ite (< d_7_3 threshold_7) 1 0) (ite (< d_7_4 threshold_7) 1 0) (ite (< d_7_5 threshold_7) 1 0) (ite (< d_7_6 threshold_7) 1 0))))
(<= k_7 (+ ?x33807 (+ ?x20740 ?x9725 ?x32955 ?x12385 ?x33817 ?x734 ?x25389)))))))))))))))))))
(check-sat)
