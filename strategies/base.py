from abc import ABC, abstractmethod


class Strategy(ABC):
    """every strategy must follow this so we can compare them fairly"""

    @abstractmethod
    def solve(self, problem, problem_id="unknown"):
        pass

    @abstractmethod
    def name(self):
        pass
