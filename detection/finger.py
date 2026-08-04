import math


def calculate_angle(a, b, c):
    """
    Calculate angle between three points
    a = first joint
    b = middle joint
    c = last joint
    """

    radians = math.atan2(
        c.y - b.y,
        c.x - b.x
    ) - math.atan2(
        a.y - b.y,
        a.x - b.x
    )

    angle = abs(math.degrees(radians))

    if angle > 180:
        angle = 360 - angle

    return angle



def count_fingers(hand_landmarks, handedness):

    fingers = 0


    lm = hand_landmarks


    # ==========================
    # Thumb
    # ==========================

    thumb_angle = calculate_angle(
        lm[2],
        lm[3],
        lm[4]
    )


    if thumb_angle > 150:
        fingers += 1



    # ==========================
    # Index finger
    # ==========================

    index_angle = calculate_angle(
        lm[5],
        lm[6],
        lm[8]
    )

    if index_angle > 160:
        fingers += 1



    # ==========================
    # Middle finger
    # ==========================

    middle_angle = calculate_angle(
        lm[9],
        lm[10],
        lm[12]
    )

    if middle_angle > 160:
        fingers += 1



    # ==========================
    # Ring finger
    # ==========================

    ring_angle = calculate_angle(
        lm[13],
        lm[14],
        lm[16]
    )

    if ring_angle > 160:
        fingers += 1



    # ==========================
    # Pinky finger
    # ==========================

    pinky_angle = calculate_angle(
        lm[17],
        lm[18],
        lm[20]
    )

    if pinky_angle > 160:
        fingers += 1



    return fingers