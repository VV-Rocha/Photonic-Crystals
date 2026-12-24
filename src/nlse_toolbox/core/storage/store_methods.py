import h5py
from pathlib import Path

from .directories import FieldDirectories, MetadataDirectories


class StorageMetadata(
    MetadataDirectories
):
    def store_metadata(
        self,
        metadata,
        index,
    ):
        file_dir = self.get_metadata_dir(index, storage_mode=True)

        file_dir = str(Path(file_dir).resolve())
        
        with h5py.File(file_dir, "w") as f:
            for group_beam_key in metadata.keys():
                _group = f.create_group(group_beam_key)
                for function_key in metadata[group_beam_key].keys():
                    _group.create_dataset(function_key, data=metadata[group_beam_key][function_key])
        f.close()


class StorageField(
    FieldDirectories,
):
    """ Class to store simulation fields to storage."""
    def store_step(
        self,
        box,
        index=None,
    ):
        """ Store the field at a given step based on storage mode.

        Args:
            index (_type_, optional): step index to store. Defaults to None.
        """
        if (self.store.lower() == "last"):
            if (index == box.solver.Nsteps):
                self.store_field(
                    box,
                    index="last",
                )
            elif (index == 0):
                self.store_field(
                    box,
                    index="0",
                )
        elif (self.store.lower() == "stride"):
            self.store_field(
                box,
                index=index,
            )
    
    def store_field(
        self,
        box,
        index=None,
    ):
        """
        Store the field to storage.
        
        Args:
            index (_type_, optional): step index to store. Defaults to None.
        """
        file_dir = self.get_field_directory(index, storage_mode=True)
        
        with h5py.File(file_dir, "w") as hf:
            for beam_key, beam_value in box.beams.items():
                hf.create_dataset(beam_key, data=beam_value.field)
        hf.close()
        
        
class Storage(
    StorageField,
    StorageMetadata,
):
    pass