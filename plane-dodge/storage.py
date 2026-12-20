class ScoreStorage:
    def __init__(self):
        self.high_score = 0

    def update(self, score):
        if score > self.high_score:
            self.high_score = score
        return self.high_score
