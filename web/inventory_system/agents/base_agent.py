class BaseAgent:
    """
    Base class for all AI agents.
    Every agent must implement:
    - load_data()
    - analyze()
    """

    def __init__(self):
        self.data = None

    def load_data(self):
        """
        Load required data for the agent
        """
        raise NotImplementedError("Subclasses must implement load_data()")

    def analyze(self):
        """
        Perform analysis and return result
        """
        raise NotImplementedError("Subclasses must implement analyze()")

    def run(self):
        """
        Main execution flow
        """
        self.load_data()
        return self.analyze()