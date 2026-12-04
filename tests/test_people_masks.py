import numpy as np

from vrecon.analysis.people_masks import own_part


def test_far_piece_is_dropped_near_piece_stays():
    m = np.zeros((300, 500), bool)
    m[100:200, 300:350] = True
    m[210:260, 305:345] = True  # legs under a rope
    m[90:110, 20:40] = True  # someone else
    k = own_part(m)
    assert k[230, 320] and not k[95, 30] and k[150, 320]


def test_hidden_middle_keeps_the_legs():
    M = np.zeros((15, 300, 500), bool)
    M[:, 50:250, 300:350] = True
    M[7, 80:220] = False
    M[7, 50:100, 20:60] = True  # someone else
    from vrecon.analysis.people_masks import own_track
    k = own_track(M)
    assert k[7, 240, 320] and k[7, 60, 320] and not k[7, 70, 30]
