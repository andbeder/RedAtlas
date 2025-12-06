"""
Unit tests for Phase 3.1: Spline Sets and Core Data Models

Tests:
- SplineSet creation, serialization, and management
- IntensityFieldSource validation and serialization
- IntensityLayer with subchannels
- Project integration with spline_sets and intensity_layers
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import unittest
from models import (
    SplineSet,
    IntensityFieldType,
    IntensityFieldSource,
    IntensityLayer,
    Subchannel,
    Project,
    Spline,
    SplinePoint,
)


class TestSplineSet(unittest.TestCase):
    """Test SplineSet model."""

    def test_create_spline_set(self):
        """Test creating a spline set."""
        spline_set = SplineSet(name="Main Roads", color=(255, 128, 0))
        self.assertEqual(spline_set.name, "Main Roads")
        self.assertEqual(spline_set.color, (255, 128, 0))
        self.assertEqual(spline_set.spline_count, 0)

    def test_add_spline(self):
        """Test adding splines to a set."""
        spline_set = SplineSet(name="Rivers")
        spline_set.add_spline("spline-123")
        spline_set.add_spline("spline-456")

        self.assertEqual(spline_set.spline_count, 2)
        self.assertTrue(spline_set.has_spline("spline-123"))
        self.assertTrue(spline_set.has_spline("spline-456"))
        self.assertFalse(spline_set.has_spline("spline-789"))

    def test_duplicate_spline_rejected(self):
        """Test that duplicate splines are rejected."""
        spline_set = SplineSet(name="Test")
        spline_set.add_spline("spline-123")

        with self.assertRaises(ValueError):
            spline_set.add_spline("spline-123")

    def test_remove_spline(self):
        """Test removing splines from a set."""
        spline_set = SplineSet(name="Test")
        spline_set.add_spline("spline-123")
        spline_set.add_spline("spline-456")

        result = spline_set.remove_spline("spline-123")
        self.assertTrue(result)
        self.assertEqual(spline_set.spline_count, 1)
        self.assertFalse(spline_set.has_spline("spline-123"))

        # Remove non-existent spline
        result = spline_set.remove_spline("spline-999")
        self.assertFalse(result)

    def test_serialization(self):
        """Test SplineSet serialization."""
        spline_set = SplineSet(name="Test Set", color=(100, 200, 50))
        spline_set.add_spline("spline-1")
        spline_set.add_spline("spline-2")

        # Serialize
        data = spline_set.to_dict()
        self.assertEqual(data["name"], "Test Set")
        self.assertEqual(data["color"], [100, 200, 50])
        self.assertEqual(len(data["spline_ids"]), 2)

        # Deserialize
        loaded = SplineSet.from_dict(data)
        self.assertEqual(loaded.name, "Test Set")
        self.assertEqual(loaded.color, (100, 200, 50))
        self.assertEqual(loaded.spline_count, 2)
        self.assertTrue(loaded.has_spline("spline-1"))

    def test_invalid_color(self):
        """Test that invalid colors are rejected."""
        with self.assertRaises(ValueError):
            SplineSet(name="Test", color=(255, 128))  # Only 2 values

        with self.assertRaises(ValueError):
            SplineSet(name="Test", color=(255, 300, 0))  # Out of range


class TestIntensityFieldSource(unittest.TestCase):
    """Test IntensityFieldSource model."""

    def test_distance_from_path_source(self):
        """Test distance from path source."""
        source = IntensityFieldSource(
            type=IntensityFieldType.DISTANCE_FROM_PATH,
            spline_set_id="set-123"
        )
        self.assertEqual(source.type, IntensityFieldType.DISTANCE_FROM_PATH)
        self.assertEqual(source.spline_set_id, "set-123")

    def test_distance_from_path_requires_spline_set_id(self):
        """Test that distance from path requires spline_set_id."""
        with self.assertRaises(ValueError):
            IntensityFieldSource(type=IntensityFieldType.DISTANCE_FROM_PATH)

    def test_distance_from_water_source(self):
        """Test distance from water source."""
        source = IntensityFieldSource(
            type=IntensityFieldType.DISTANCE_FROM_WATER,
            water_mask_path="C:/path/to/water.png"
        )
        self.assertEqual(source.type, IntensityFieldType.DISTANCE_FROM_WATER)
        self.assertEqual(source.water_mask_path, "C:/path/to/water.png")

    def test_distance_from_water_requires_path(self):
        """Test that distance from water requires water_mask_path."""
        with self.assertRaises(ValueError):
            IntensityFieldSource(type=IntensityFieldType.DISTANCE_FROM_WATER)

    def test_altitude_source(self):
        """Test altitude source."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=100.0,
            max_value=1000.0,
            invert=True
        )
        self.assertEqual(source.type, IntensityFieldType.ALTITUDE)
        self.assertEqual(source.min_value, 100.0)
        self.assertEqual(source.max_value, 1000.0)
        self.assertTrue(source.invert)

    def test_invalid_min_max_values(self):
        """Test that min >= max is rejected."""
        with self.assertRaises(ValueError):
            IntensityFieldSource(
                type=IntensityFieldType.ALTITUDE,
                min_value=1000.0,
                max_value=100.0
            )

    def test_serialization(self):
        """Test IntensityFieldSource serialization."""
        source = IntensityFieldSource(
            type=IntensityFieldType.SLOPE,
            min_value=0.0,
            max_value=45.0,
            invert=False
        )

        data = source.to_dict()
        self.assertEqual(data["type"], "slope")
        self.assertEqual(data["min_value"], 0.0)
        self.assertEqual(data["max_value"], 45.0)

        loaded = IntensityFieldSource.from_dict(data)
        self.assertEqual(loaded.type, IntensityFieldType.SLOPE)
        self.assertEqual(loaded.min_value, 0.0)
        self.assertEqual(loaded.max_value, 45.0)


class TestSubchannel(unittest.TestCase):
    """Test Subchannel model."""

    def test_create_subchannel(self):
        """Test creating a subchannel."""
        subchannel = Subchannel(name="Dense Flowers", color=(0, 255, 0))
        self.assertEqual(subchannel.name, "Dense Flowers")
        self.assertEqual(subchannel.color, (0, 255, 0))
        self.assertEqual(len(subchannel.species_assignments), 0)

    def test_serialization(self):
        """Test Subchannel serialization."""
        subchannel = Subchannel(name="Test", color=(128, 128, 128))

        data = subchannel.to_dict()
        self.assertEqual(data["name"], "Test")
        self.assertEqual(data["color"], [128, 128, 128])

        loaded = Subchannel.from_dict(data)
        self.assertEqual(loaded.name, "Test")
        self.assertEqual(loaded.color, (128, 128, 128))


class TestIntensityLayer(unittest.TestCase):
    """Test IntensityLayer model."""

    def test_create_layer(self):
        """Test creating an intensity layer."""
        source = IntensityFieldSource(
            type=IntensityFieldType.DISTANCE_FROM_PATH,
            spline_set_id="set-123"
        )
        layer = IntensityLayer(
            name="Flowers",
            priority=5,
            source=source
        )

        self.assertEqual(layer.name, "Flowers")
        self.assertEqual(layer.priority, 5)
        self.assertEqual(layer.source.type, IntensityFieldType.DISTANCE_FROM_PATH)

    def test_add_subchannel(self):
        """Test adding subchannels."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=100.0
        )
        layer = IntensityLayer(name="Test", priority=1, source=source)

        layer.add_subchannel("Sparse", color=(255, 0, 0))
        layer.add_subchannel("Medium", color=(0, 255, 0))
        layer.add_subchannel("Dense", color=(0, 0, 255))

        self.assertEqual(len(layer.subchannels), 3)
        self.assertEqual(layer.subchannels[0].name, "Sparse")

    def test_max_3_subchannels(self):
        """Test that max 3 subchannels are allowed."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=100.0
        )
        layer = IntensityLayer(name="Test", priority=1, source=source)

        layer.add_subchannel("1", (255, 0, 0))
        layer.add_subchannel("2", (0, 255, 0))
        layer.add_subchannel("3", (0, 0, 255))

        with self.assertRaises(ValueError):
            layer.add_subchannel("4", (255, 255, 0))

    def test_subchannel_thresholds(self):
        """Test setting subchannel thresholds."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=100.0
        )
        layer = IntensityLayer(name="Test", priority=1, source=source)

        layer.set_subchannel_thresholds([0.3, 0.7])
        self.assertEqual(layer.subchannel_thresholds, [0.3, 0.7])

    def test_invalid_thresholds(self):
        """Test that invalid thresholds are rejected."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=100.0
        )
        layer = IntensityLayer(name="Test", priority=1, source=source)

        # Unsorted thresholds
        with self.assertRaises(ValueError):
            layer.set_subchannel_thresholds([0.7, 0.3])

        # Out of range
        with self.assertRaises(ValueError):
            layer.set_subchannel_thresholds([1.5])

        # Too many thresholds
        with self.assertRaises(ValueError):
            layer.set_subchannel_thresholds([0.2, 0.5, 0.8])

    def test_serialization(self):
        """Test IntensityLayer serialization."""
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=500.0,
            max_value=1500.0
        )
        layer = IntensityLayer(name="Test Layer", priority=10, source=source)
        layer.add_subchannel("Sub1", (255, 0, 0))
        layer.set_subchannel_thresholds([0.5])

        data = layer.to_dict()
        self.assertEqual(data["name"], "Test Layer")
        self.assertEqual(data["priority"], 10)
        self.assertEqual(len(data["subchannels"]), 1)
        self.assertEqual(data["subchannel_thresholds"], [0.5])

        loaded = IntensityLayer.from_dict(data)
        self.assertEqual(loaded.name, "Test Layer")
        self.assertEqual(loaded.priority, 10)
        self.assertEqual(len(loaded.subchannels), 1)
        self.assertEqual(loaded.subchannel_thresholds, [0.5])


class TestProjectIntegration(unittest.TestCase):
    """Test Project integration with Phase 3.1 models."""

    def test_project_has_spline_sets(self):
        """Test that Project can store spline sets."""
        project = Project.create_new("Test")
        self.assertEqual(len(project.spline_sets), 0)
        self.assertEqual(len(project.intensity_layers), 0)

    def test_add_spline_set_to_project(self):
        """Test adding spline sets to project."""
        project = Project.create_new("Test")

        spline_set = SplineSet(name="Roads", color=(255, 0, 0))
        project.add_spline_set(spline_set)

        self.assertEqual(len(project.spline_sets), 1)
        self.assertEqual(project.spline_sets[0].name, "Roads")

    def test_remove_spline_set_from_project(self):
        """Test removing spline sets from project."""
        project = Project.create_new("Test")

        spline_set = SplineSet(name="Roads", color=(255, 0, 0))
        project.add_spline_set(spline_set)

        result = project.remove_spline_set(spline_set.id)
        self.assertTrue(result)
        self.assertEqual(len(project.spline_sets), 0)

    def test_get_spline_set_by_id(self):
        """Test getting spline set by ID."""
        project = Project.create_new("Test")

        spline_set = SplineSet(name="Roads", color=(255, 0, 0))
        project.add_spline_set(spline_set)

        found = project.get_spline_set_by_id(spline_set.id)
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "Roads")

    def test_get_spline_set_by_name(self):
        """Test getting spline set by name."""
        project = Project.create_new("Test")

        spline_set = SplineSet(name="Roads", color=(255, 0, 0))
        project.add_spline_set(spline_set)

        found = project.get_spline_set_by_name("Roads")
        self.assertIsNotNone(found)
        self.assertEqual(found.id, spline_set.id)

    def test_add_intensity_layer_to_project(self):
        """Test adding intensity layers to project."""
        project = Project.create_new("Test")

        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=1000.0
        )
        layer = IntensityLayer(name="Flowers", priority=5, source=source)
        project.add_intensity_layer(layer)

        self.assertEqual(len(project.intensity_layers), 1)
        self.assertEqual(project.intensity_layers[0].name, "Flowers")

    def test_get_sorted_intensity_layers(self):
        """Test getting intensity layers sorted by priority."""
        project = Project.create_new("Test")

        # Add layers with different priorities
        source1 = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=1000.0
        )
        layer1 = IntensityLayer(name="Layer1", priority=10, source=source1)

        source2 = IntensityFieldSource(
            type=IntensityFieldType.SLOPE,
            min_value=0.0,
            max_value=45.0
        )
        layer2 = IntensityLayer(name="Layer2", priority=3, source=source2)

        project.add_intensity_layer(layer1)
        project.add_intensity_layer(layer2)

        sorted_layers = project.get_sorted_intensity_layers()
        self.assertEqual(len(sorted_layers), 2)
        self.assertEqual(sorted_layers[0].priority, 3)  # Lower priority first
        self.assertEqual(sorted_layers[1].priority, 10)

    def test_project_serialization_with_phase3_fields(self):
        """Test Project serialization with Phase 3 fields."""
        project = Project.create_new("Test")

        # Add spline set
        spline_set = SplineSet(name="Roads", color=(255, 0, 0))
        project.add_spline_set(spline_set)

        # Add intensity layer
        source = IntensityFieldSource(
            type=IntensityFieldType.ALTITUDE,
            min_value=0.0,
            max_value=1000.0
        )
        layer = IntensityLayer(name="Flowers", priority=5, source=source)
        project.add_intensity_layer(layer)

        # Serialize
        data = project.to_dict()
        self.assertEqual(len(data["spline_sets"]), 1)
        self.assertEqual(len(data["intensity_layers"]), 1)
        self.assertEqual(data["version"], "3.0")

        # Deserialize
        loaded = Project.from_dict(data)
        self.assertEqual(len(loaded.spline_sets), 1)
        self.assertEqual(loaded.spline_sets[0].name, "Roads")
        self.assertEqual(len(loaded.intensity_layers), 1)
        self.assertEqual(loaded.intensity_layers[0].name, "Flowers")


def run_tests():
    """Run all tests and print results."""
    print("=" * 60)
    print("Running Phase 3.1 Tests")
    print("=" * 60)

    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestSplineSet))
    suite.addTests(loader.loadTestsFromTestCase(TestIntensityFieldSource))
    suite.addTests(loader.loadTestsFromTestCase(TestSubchannel))
    suite.addTests(loader.loadTestsFromTestCase(TestIntensityLayer))
    suite.addTests(loader.loadTestsFromTestCase(TestProjectIntegration))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success: {result.wasSuccessful()}")
    print("=" * 60)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
