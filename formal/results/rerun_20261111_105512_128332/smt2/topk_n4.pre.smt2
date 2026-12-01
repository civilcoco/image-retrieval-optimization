; For any 4 integer distances and every legal k, selection equals lexicographic rank<k
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun k_4 () Int)
(declare-fun threshold_4 () Int)
(declare-fun d_4_3 () Int)
(declare-fun d_4_2 () Int)
(declare-fun d_4_1 () Int)
(declare-fun d_4_0 () Int)
(assert
 (>= k_4 1))
(assert
 (<= k_4 4))
(assert
 (let ((?x32960 (+ (ite (< d_4_0 threshold_4) 1 0) (ite (< d_4_1 threshold_4) 1 0) (ite (< d_4_2 threshold_4) 1 0) (ite (< d_4_3 threshold_4) 1 0))))
 (< ?x32960 k_4)))
(assert
 (let (($x13402 (= d_4_3 threshold_4)))
(let ((?x32738 (ite $x13402 1 0)))
(let (($x28258 (= d_4_2 threshold_4)))
(let ((?x31779 (ite $x28258 1 0)))
(let (($x29499 (= d_4_1 threshold_4)))
(let ((?x33837 (ite $x29499 1 0)))
(let (($x25448 (= d_4_0 threshold_4)))
(let ((?x14213 (ite $x25448 1 0)))
(let ((?x32960 (+ (ite (< d_4_0 threshold_4) 1 0) (ite (< d_4_1 threshold_4) 1 0) (ite (< d_4_2 threshold_4) 1 0) (ite (< d_4_3 threshold_4) 1 0))))
(<= k_4 (+ ?x32960 (+ ?x14213 ?x33837 ?x31779 ?x32738)))))))))))))
(check-sat)
