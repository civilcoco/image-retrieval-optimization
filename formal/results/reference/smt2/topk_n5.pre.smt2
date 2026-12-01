; For any 5 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_5 () Int)
(declare-fun threshold_5 () Int)
(declare-fun d_5_4 () Int)
(declare-fun d_5_3 () Int)
(declare-fun d_5_2 () Int)
(declare-fun d_5_1 () Int)
(declare-fun d_5_0 () Int)
(assert
 (>= k_5 1))
(assert
 (<= k_5 5))
(assert
 (let ((?x24852 (+ (ite (< d_5_0 threshold_5) 1 0) (ite (< d_5_1 threshold_5) 1 0) (ite (< d_5_2 threshold_5) 1 0) (ite (< d_5_3 threshold_5) 1 0) (ite (< d_5_4 threshold_5) 1 0))))
 (< ?x24852 k_5)))
(assert
 (let (($x29479 (= d_5_4 threshold_5)))
(let ((?x7495 (ite $x29479 1 0)))
(let (($x24720 (= d_5_3 threshold_5)))
(let ((?x32264 (ite $x24720 1 0)))
(let (($x28681 (= d_5_2 threshold_5)))
(let ((?x26685 (ite $x28681 1 0)))
(let (($x29355 (= d_5_1 threshold_5)))
(let ((?x27771 (ite $x29355 1 0)))
(let (($x9539 (= d_5_0 threshold_5)))
(let ((?x29237 (ite $x9539 1 0)))
(let ((?x24852 (+ (ite (< d_5_0 threshold_5) 1 0) (ite (< d_5_1 threshold_5) 1 0) (ite (< d_5_2 threshold_5) 1 0) (ite (< d_5_3 threshold_5) 1 0) (ite (< d_5_4 threshold_5) 1 0))))
(<= k_5 (+ ?x24852 (+ ?x29237 ?x27771 ?x26685 ?x32264 ?x7495)))))))))))))))
(check-sat)
