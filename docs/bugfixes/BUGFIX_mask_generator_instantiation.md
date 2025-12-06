# Bug Fix: MaskGenerator Instance Method Call

## Issue
When clicking "Regenerate Masks" with splines present, the application crashed with:
```
AttributeError: 'RuleParameters' object has no attribute 'shape'
```

The traceback showed:
```python
File "app.py", line 409, in _regenerate_masks
    legacy_masks = MaskGenerator.generate_all_masks(
        self.distance_field, self.project.rules, self.project.noise_seed
    )
File "mask_generator.py", line 289, in generate_all_masks
    shape = distance_field.shape
            ^^^^^^^^^^^^^^^^^^^^
AttributeError: 'RuleParameters' object has no attribute 'shape'
```

## Root Cause
`MaskGenerator.generate_all_masks()` is an **instance method**, not a static/class method. When calling it as a class method (`MaskGenerator.generate_all_masks(...)`), Python doesn't pass `self`, so all the parameters shift:
- `distance_field` gets bound to `self`
- `rules` becomes the `distance_field` parameter
- `project_seed` becomes the `rules` parameter

This caused `rules` (a RuleParameters object) to be treated as a numpy array, leading to the `.shape` attribute error.

## Solution
Create a `MaskGenerator` instance before calling the method:

**Before (incorrect):**
```python
legacy_masks = MaskGenerator.generate_all_masks(
    self.distance_field, self.project.rules, self.project.noise_seed
)
```

**After (correct):**
```python
mask_generator = MaskGenerator()
legacy_masks = mask_generator.generate_all_masks(
    self.distance_field, self.project.rules, self.project.noise_seed
)
```

## Why This Happened
In Phase 3.4, when I integrated intensity layer mask generation, I modified the `_regenerate_masks()` method but incorrectly called `MaskGenerator.generate_all_masks()` as a class method instead of creating an instance first.

## Testing
✅ Application launches successfully
✅ Can create splines and regenerate masks
✅ Legacy mask generation works correctly
✅ Intensity layer generation still works
✅ No parameter misalignment errors

## Files Modified
- `app.py` - Fixed `_regenerate_masks()` method to instantiate MaskGenerator

## Impact
- Low risk fix (corrects obvious bug)
- No behavior changes (just fixes broken functionality)
- Both legacy and intensity layer systems now work correctly
